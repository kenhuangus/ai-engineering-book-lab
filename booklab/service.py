from __future__ import annotations

import hashlib
import hmac
import os
import json
import secrets
import uuid
from dataclasses import fields
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .evaluator import Evaluator
from .feedback import deterministic_feedback
from .models import Attempt, Evaluation
from .registry import LabRegistry
from .store import JsonStore
from .snapshots import LocalSnapshotBroker
from .live_feedback import LiveFeedbackService


def now() -> str:
    return datetime.now(UTC).isoformat()


class BookLabService:
    def __init__(self, root: Path, data_path: Path | None = None):
        self.root = root.resolve()
        self.registry = LabRegistry(self.root / "labs").load()
        self.store = JsonStore(data_path or self.root / "data" / "booklab.json")
        self.evaluator = Evaluator()
        self.snapshots = LocalSnapshotBroker(self.root / "data" / "snapshots")
        configured_key = os.environ.get("PORTFOLIO_SIGNING_KEY")
        if os.environ.get("K_SERVICE") and not configured_key:
            raise RuntimeError("PORTFOLIO_SIGNING_KEY is required in hosted mode")
        self.portfolio_key = configured_key.encode() if configured_key else secrets.token_bytes(32)
        self.hosted_seeded_only = os.environ.get("BOOKLAB_HOSTED_SEEDED_ONLY", "").lower() in {"1", "true", "yes"} or bool(os.environ.get("K_SERVICE"))
        self.allowed_demo_hashes = {
            hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (self.root / "labs").glob("*/**/*.py")
            if path.is_file() and path.parent.name in {"starter", "seeds"}
        }
        self.live_feedback_service = LiveFeedbackService()
        self.demo_max_attempts = max(1, min(int(os.environ.get("BOOKLAB_DEMO_MAX_ATTEMPTS", "100")), 1000))
        self.demo_attempt_ttl_seconds = max(300, min(int(os.environ.get("BOOKLAB_DEMO_ATTEMPT_TTL_SECONDS", "86400")), 604800))
        self.demo_max_evaluations_per_attempt = max(1, min(int(os.environ.get("BOOKLAB_DEMO_MAX_EVALUATIONS_PER_ATTEMPT", "20")), 100))

    def _assert_source_allowed(self, source: str) -> None:
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        if self.hosted_seeded_only and digest not in self.allowed_demo_hashes:
            raise ValueError("hosted judge mode evaluates only server-owned starter and prepared seed variants; run locally for free-form editing")

    def _owner_id(self, session_token: str) -> str:
        return hmac.new(self.portfolio_key, session_token.encode(), hashlib.sha256).hexdigest()

    def assert_owner(self, attempt_id: str, session_token: str | None) -> Attempt:
        attempt = self._attempt(attempt_id)
        if not attempt.owner_id or not session_token:
            raise KeyError(attempt_id)
        if not hmac.compare_digest(attempt.owner_id, self._owner_id(session_token)):
            raise KeyError(attempt_id)
        return attempt

    def prune_demo_data(self) -> list[str]:
        cutoff = (datetime.now(UTC) - timedelta(seconds=self.demo_attempt_ttl_seconds)).isoformat()
        # Leave one slot for the attempt about to be created.
        return self.store.prune_attempts(cutoff, max(0, self.demo_max_attempts - 1))

    @staticmethod
    def _public_attempt(attempt: Attempt) -> dict[str, Any]:
        value = attempt.dict()
        value.pop("owner_id", None)
        return value

    def create_attempt(self, lab_id: str, prediction: str = "", session_token: str = "") -> dict[str, Any]:
        lab = self.registry.get(lab_id)
        self.prune_demo_data()
        timestamp = now()
        attempt = Attempt(str(uuid.uuid4()), lab.id, lab.version, "editing", prediction[:1000], lab.starter, timestamp, timestamp)
        attempt.owner_id = self._owner_id(session_token) if session_token else ""
        self.store.put("attempts", attempt.id, attempt.dict())
        return self._public_attempt(attempt)

    def _attempt(self, attempt_id: str) -> Attempt:
        raw = self.store.get("attempts", attempt_id)
        allowed = {f.name for f in fields(Attempt)}
        return Attempt(**{k: v for k, v in raw.items() if k in allowed})

    def save_source(self, attempt_id: str, source: str) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        if len(source.encode()) > 32_000:
            raise ValueError("source exceeds 32 KB")
        self._assert_source_allowed(source)
        attempt.source = source
        attempt.state = "editing"
        attempt.updated_at = now()
        self.store.put("attempts", attempt.id, attempt.dict())
        return self._public_attempt(attempt)

    def evaluate(self, attempt_id: str) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        self._assert_source_allowed(attempt.source)
        lab = self.registry.get(attempt.lab_id)
        # The runner consumes a one-time handoff and independently verifies the
        # expected digest. It never receives storage credentials.
        token = self.snapshots.stage(attempt.source.encode("utf-8"))
        source_bytes, expected_hash = self.snapshots.consume(token)
        evaluation = self.evaluator.evaluate(lab, attempt.id, source_bytes.decode("utf-8"), expected_hash)
        self.store.put("evaluations", evaluation.id, evaluation.dict())
        attempt.evaluations.append(evaluation.id)
        while len(attempt.evaluations) > self.demo_max_evaluations_per_attempt:
            self.store.delete("evaluations", attempt.evaluations.pop(0))
        attempt.state = "completed" if evaluation.status == "passed" else "feedback_ready"
        attempt.updated_at = now()
        self.store.put("attempts", attempt.id, attempt.dict())
        return evaluation.dict()

    def evaluation(self, evaluation_id: str) -> Evaluation:
        raw = self.store.get("evaluations", evaluation_id)
        from .models import Evidence
        raw["evidence"] = [Evidence(**x) for x in raw["evidence"]]
        return Evaluation(**raw)

    def feedback(self, attempt_id: str, advance: bool = False) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        if not attempt.evaluations:
            raise ValueError("run an evaluation before requesting feedback")
        if advance:
            lab = self.registry.get(attempt.lab_id)
            attempt.hint_level = min(attempt.hint_level + 1, len(lab.hints) - 1)
            self.store.put("attempts", attempt.id, attempt.dict())
        evaluation = self.evaluation(attempt.evaluations[-1])
        return deterministic_feedback(self.registry.get(attempt.lab_id), evaluation, attempt.hint_level)

    def live_feedback(self, attempt_id: str) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        if not attempt.evaluations:
            raise ValueError("run an evaluation before requesting feedback")
        evaluation = self.evaluation(attempt.evaluations[-1])
        result = self.live_feedback_service.generate(
            attempt.id, self.registry.get(attempt.lab_id), evaluation, attempt.hint_level
        )
        record_id = str(uuid.uuid4())
        self.store.put("feedback", record_id, {"id": record_id, "attempt_id": attempt.id, **result})
        return {"id": record_id, **result}

    def submit_learning(self, attempt_id: str, explanation: str, transfer_answer: str) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        lab = self.registry.get(attempt.lab_id)
        attempt.explanation = explanation[:2000]
        attempt.transfer_answer = transfer_answer[:500]
        expected = str(lab.transfer["expected"]).strip().lower()
        attempt.transfer_passed = transfer_answer.strip().lower() == expected
        attempt.updated_at = now()
        self.store.put("attempts", attempt.id, attempt.dict())
        return self.mastery(attempt_id)

    def mastery(self, attempt_id: str) -> dict[str, Any]:
        attempt = self._attempt(attempt_id)
        lab = self.registry.get(attempt.lab_id)
        latest = self.evaluation(attempt.evaluations[-1]) if attempt.evaluations else None
        demonstrated = latest.demonstrated_objectives if latest else []
        return {
            "attempt_id": attempt.id,
            "lab_id": lab.id,
            "code_objectives": [{"id": x.id, "description": x.description, "demonstrated": x.id in demonstrated} for x in lab.objectives],
            "prediction_recorded": bool(attempt.prediction.strip()),
            "explanation_recorded": len(attempt.explanation.strip()) >= 20,
            "transfer_passed": attempt.transfer_passed,
            "complete": len(demonstrated) == len(lab.objectives) and len(attempt.explanation.strip()) >= 20 and attempt.transfer_passed is True,
        }

    def analytics(self) -> dict[str, Any]:
        attempts = self.store.values("attempts")
        evaluations = self.store.values("evaluations")
        by_lab: dict[str, dict[str, int]] = {}
        for attempt in attempts:
            item = by_lab.setdefault(attempt["lab_id"], {"attempts": 0, "completed_code": 0, "hints_used": 0, "transfer_passed": 0})
            item["attempts"] += 1
            item["hints_used"] += int(attempt.get("hint_level", 0))
            item["transfer_passed"] += int(attempt.get("transfer_passed") is True)
            if attempt.get("evaluations"):
                last = next((x for x in evaluations if x["id"] == attempt["evaluations"][-1]), None)
                item["completed_code"] += int(bool(last and last["status"] == "passed"))
        return {"cohort": "Anonymous demo", "attempt_count": len(attempts), "evaluation_count": len(evaluations), "labs": by_lab}

    def recommendations(self, attempt_id: str) -> list[dict[str, str]]:
        mastery = self.mastery(attempt_id)
        unresolved = [x["id"] for x in mastery["code_objectives"] if not x["demonstrated"]]
        if unresolved:
            return [{"lab_id": mastery["lab_id"], "reason": f"Retry evidence for {', '.join(unresolved)}"}]
        order = ["function-calling", "rag", "evaluation", "tool-agent", "secure-agent", "reliability"]
        current = order.index(mastery["lab_id"])
        next_id = order[min(current + 1, len(order) - 1)]
        return [{"lab_id": next_id, "reason": "Prerequisite code outcomes are demonstrated; continue to the adjacent production skill."}]

    def portfolio(self, attempt_id: str) -> dict[str, Any]:
        mastery = self.mastery(attempt_id)
        attempt = self._attempt(attempt_id)
        artifact = {"schema": "BookLabPortfolioV1", "issued_at": now(), "lab_id": attempt.lab_id, "lab_version": attempt.lab_version, "mastery": mastery}
        artifact["disclosure"] = "Practice evidence; not an accredited credential. Hidden checks and learner code are excluded."
        payload = json.dumps(artifact, sort_keys=True, separators=(",", ":")).encode()
        artifact["signature"] = hmac.new(self.portfolio_key, payload, hashlib.sha256).hexdigest()
        return artifact

    def verify_portfolio(self, artifact: dict[str, Any]) -> dict[str, bool]:
        candidate = dict(artifact)
        signature = str(candidate.pop("signature", ""))
        payload = json.dumps(candidate, sort_keys=True, separators=(",", ":")).encode()
        expected = hmac.new(self.portfolio_key, payload, hashlib.sha256).hexdigest()
        return {"valid": bool(signature) and hmac.compare_digest(signature, expected)}

    def reset_attempt(self, attempt_id: str) -> dict[str, str]:
        attempt = self._attempt(attempt_id)
        for evaluation_id in attempt.evaluations:
            self.store.delete("evaluations", evaluation_id)
        for feedback in self.store.values("feedback"):
            if feedback.get("attempt_id") == attempt_id:
                self.store.delete("feedback", feedback["id"])
        self.store.delete("attempts", attempt_id)
        return {"status": "reset", "attempt_id": attempt_id}

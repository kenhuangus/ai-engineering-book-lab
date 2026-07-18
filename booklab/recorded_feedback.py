from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from .evaluator import Evaluator
from .live_feedback import LiveFeedbackPayload
from .registry import LabRegistry

SCHEMA = "BookLabRecordedFeedbackV1"
FORBIDDEN_KEY_NORMALIZED = {
    "source", "starter", "hiddentests", "referencesolution", "apikey", "openaiapikey",
    "promptinput", "scenarioinputs", "expectedvalues", "authorization",
}
SECRET_PATTERN = re.compile(r"(?i)(?:sk-[a-z0-9_-]{12,}|bearer\s+[a-z0-9._-]{12,})")


class RecordedFeedbackError(ValueError):
    pass


def canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        clean = {}
        for key, item in value.items():
            if _is_forbidden_key(str(key)):
                continue
            clean[key] = _sanitize(item)
        return clean
    if isinstance(value, list):
        return [_sanitize(x) for x in value]
    if isinstance(value, str):
        return SECRET_PATTERN.sub("[REDACTED]", value)[:4000]
    return value


def _is_forbidden_key(key: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", key.lower())
    return normalized in FORBIDDEN_KEY_NORMALIZED or "secret" in normalized


def build_recorded_artifact(feedback: dict[str, Any], lab_id: str, lab_version: str) -> dict[str, Any]:
    provenance = feedback.get("provenance", {})
    required = {"model", "prompt_version", "generated_at", "evaluation_id", "snapshot_hash", "evidence_ids"}
    if not required.issubset(provenance):
        raise RecordedFeedbackError("live feedback provenance is incomplete")
    public_feedback = {
        key: feedback.get(key)
        for key in ("summary", "demonstrated_objectives", "unresolved_objectives", "misconceptions", "hint", "next_experiment", "evidence_citations")
    }
    try:
        public_feedback = LiveFeedbackPayload.model_validate(public_feedback).model_dump()
    except Exception as exc:
        raise RecordedFeedbackError("live feedback payload is not valid for recording") from exc
    artifact = _sanitize({
        "schema": SCHEMA,
        "lab_id": lab_id,
        "lab_version": lab_version,
        "source_mode": "live",
        "feedback": public_feedback,
        "provenance": {
            "model": provenance["model"],
            "prompt_version": provenance["prompt_version"],
            "generated_at": provenance["generated_at"],
            "evaluation_id": provenance["evaluation_id"],
            "snapshot_hash": provenance["snapshot_hash"],
            "evidence_ids": provenance["evidence_ids"],
            "provider_request_id": provenance.get("provider_request_id", ""),
        },
        "disclosure": "Recorded live model guidance for one exact seeded snapshot; deterministic evidence remains authoritative.",
    })
    artifact["artifact_sha256"] = hashlib.sha256(canonical_bytes(artifact)).hexdigest()
    return artifact


def write_recorded_artifact(path: Path, artifact: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def verify_recorded_artifact(path: Path, root: Path) -> dict[str, Any]:
    if not path.is_file():
        raise RecordedFeedbackError(f"recorded feedback artifact is missing: {path}")
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecordedFeedbackError("recorded feedback artifact is not valid JSON") from exc
    if artifact.get("schema") != SCHEMA or artifact.get("source_mode") != "live":
        raise RecordedFeedbackError("recorded feedback schema or mode is invalid")
    checksum = str(artifact.get("artifact_sha256", ""))
    unsigned = dict(artifact); unsigned.pop("artifact_sha256", None)
    if not checksum or checksum != hashlib.sha256(canonical_bytes(unsigned)).hexdigest():
        raise RecordedFeedbackError("recorded feedback checksum is invalid")
    serialized = canonical_bytes(artifact).decode("utf-8")
    if SECRET_PATTERN.search(serialized):
        raise RecordedFeedbackError("recorded feedback contains a secret-like value")
    if any(_is_forbidden_key(key) for key in _all_keys(artifact)):
        raise RecordedFeedbackError("recorded feedback contains forbidden source or secret fields")

    registry = LabRegistry(root / "labs").load()
    try:
        lab = registry.get(str(artifact["lab_id"]))
    except (KeyError, TypeError) as exc:
        raise RecordedFeedbackError("recorded feedback references an unknown lab") from exc
    if artifact.get("lab_version") != lab.version:
        raise RecordedFeedbackError("recorded feedback lab version does not match the package")
    expected_run = Evaluator().evaluate(lab, "recorded-verifier", lab.starter)
    provenance = artifact.get("provenance", {})
    if not isinstance(provenance, dict):
        raise RecordedFeedbackError("recorded feedback provenance is invalid")
    try:
        datetime.fromisoformat(str(provenance.get("generated_at", "")).replace("Z", "+00:00"))
    except ValueError as exc:
        raise RecordedFeedbackError("recorded feedback generation time is invalid") from exc
    if not isinstance(provenance.get("model"), str) or not provenance["model"].strip() or not isinstance(provenance.get("prompt_version"), str) or not provenance["prompt_version"].strip():
        raise RecordedFeedbackError("recorded feedback model provenance is invalid")
    snapshot_hash = str(provenance.get("snapshot_hash", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", snapshot_hash):
        raise RecordedFeedbackError("recorded feedback snapshot hash is invalid")
    if snapshot_hash != expected_run.snapshot_hash:
        raise RecordedFeedbackError("recorded feedback snapshot is not bound to the release starter")
    try:
        uuid.UUID(str(provenance.get("evaluation_id", "")))
    except ValueError as exc:
        raise RecordedFeedbackError("recorded feedback evaluation id is invalid") from exc
    expected_evidence = {x.evidence_id for x in expected_run.evidence}
    evidence_ids = provenance.get("evidence_ids", [])
    if not isinstance(evidence_ids, list) or len(evidence_ids) != len(set(evidence_ids)) or set(evidence_ids) != expected_evidence:
        raise RecordedFeedbackError("recorded feedback evidence binding is incomplete")
    try:
        feedback = LiveFeedbackPayload.model_validate(artifact.get("feedback", {})).model_dump()
    except Exception as exc:
        raise RecordedFeedbackError("recorded feedback payload is invalid") from exc
    if not set(feedback.get("evidence_citations", [])).issubset(expected_evidence):
        raise RecordedFeedbackError("recorded feedback cites nonexistent evidence")
    if not set(feedback.get("demonstrated_objectives", [])).issubset(set(expected_run.demonstrated_objectives)):
        raise RecordedFeedbackError("recorded feedback claims unsupported mastery")
    expected_unresolved = {x.id for x in lab.objectives} - set(feedback["demonstrated_objectives"])
    if len(feedback["demonstrated_objectives"]) != len(set(feedback["demonstrated_objectives"])) or set(feedback["unresolved_objectives"]) != expected_unresolved:
        raise RecordedFeedbackError("recorded feedback mastery partition is invalid")
    return {"valid": True, "lab_id": lab.id, "snapshot_hash": expected_run.snapshot_hash, "model": provenance.get("model")}


def _all_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return {str(k) for k in value} | set().union(*(_all_keys(v) for v in value.values()), set())
    if isinstance(value, list):
        return set().union(*(_all_keys(v) for v in value), set())
    return set()

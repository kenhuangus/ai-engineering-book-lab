"""Explicit opt-in runtime smoke test; ordinary tests never invoke this file."""
from __future__ import annotations

import os
import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from booklab.live_feedback import FeedbackUnavailable
from booklab.service import BookLabService
from booklab.recorded_feedback import build_recorded_artifact, write_recorded_artifact


def main() -> int:
    parser = argparse.ArgumentParser(description="Explicit live feedback runtime verification")
    parser.add_argument("--record", type=Path, help="write a sanitized, snapshot-bound recorded feedback artifact")
    args = parser.parse_args()
    if os.environ.get("BOOKLAB_LIVE_FEEDBACK_ENABLED", "").lower() not in {"1", "true", "yes"}:
        print("SKIP: set BOOKLAB_LIVE_FEEDBACK_ENABLED=true for explicit runtime verification")
        return 0
    if not os.environ.get("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY is required for explicit runtime verification", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as temp:
        service = BookLabService(ROOT, Path(temp) / "store.json")
        attempt = service.create_attempt("secure-agent", "The starter probably skips approval.")
        service.evaluate(attempt["id"])
        try:
            feedback = service.live_feedback(attempt["id"])
        except FeedbackUnavailable as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        provenance = feedback["provenance"]
        if args.record:
            lab = service.registry.get(attempt["lab_id"])
            artifact = build_recorded_artifact(feedback, lab.id, lab.version)
            write_recorded_artifact(args.record, artifact)
            print(f"RECORDED: {args.record}")
        print(f"PASS: live structured feedback; model={provenance['model']} prompt={provenance['prompt_version']} evaluation={provenance['evaluation_id']}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

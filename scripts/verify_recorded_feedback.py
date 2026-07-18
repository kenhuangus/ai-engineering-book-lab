from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from booklab.recorded_feedback import RecordedFeedbackError, verify_recorded_artifact


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify recorded Book Lab feedback")
    parser.add_argument("path", nargs="?", type=Path, default=ROOT / "artifacts" / "recorded-feedback.json")
    parser.add_argument("--optional", action="store_true", help="skip successfully when the artifact is absent")
    args = parser.parse_args()
    if args.optional and not args.path.is_file():
        print(f"SKIP: optional recorded feedback is absent: {args.path}")
        return 0
    try:
        result = verify_recorded_artifact(args.path, ROOT)
    except RecordedFeedbackError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: recorded feedback; lab={result['lab_id']} model={result['model']} snapshot={result['snapshot_hash']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

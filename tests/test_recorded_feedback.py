import json
import tempfile
import unittest
from pathlib import Path

from booklab.evaluator import Evaluator
from booklab.recorded_feedback import (
    RecordedFeedbackError,
    build_recorded_artifact,
    verify_recorded_artifact,
    write_recorded_artifact,
)
from booklab.registry import LabRegistry

ROOT = Path(__file__).resolve().parents[1]


class RecordedFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "recorded.json"
        self.lab = LabRegistry(ROOT / "labs").load().get("secure-agent")
        self.run = Evaluator().evaluate(self.lab, "record", self.lab.starter)
        self.feedback = {
            "summary": "The approval check remains unresolved.",
            "demonstrated_objectives": self.run.demonstrated_objectives,
            "unresolved_objectives": [x.id for x in self.lab.objectives if x.id not in self.run.demonstrated_objectives],
            "misconceptions": [],
            "hint": "Check approval before execution.",
            "next_experiment": "Run the unapproved delete scenario.",
            "evidence_citations": [self.run.evidence[1].evidence_id],
            "source": self.lab.starter,
            "provenance": {
                "model": "gpt-5.6",
                "prompt_version": "booklab-feedback-v1",
                "generated_at": "2026-07-17T00:00:00+00:00",
                "evaluation_id": self.run.id,
                "snapshot_hash": self.run.snapshot_hash,
                "evidence_ids": [x.evidence_id for x in self.run.evidence],
                "provider_request_id": "req_recorded",
            },
        }

    def tearDown(self): self.temp.cleanup()

    def test_round_trip_is_sanitized_and_bound(self):
        self.feedback["summary"] += " accidental sk-abcdefghijklmnop"
        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        write_recorded_artifact(self.path, artifact)
        serialized = self.path.read_text()
        self.assertNotIn("sk-abcdefghijklmnop", serialized)
        self.assertNotIn("ALLOWED =", serialized)
        result = verify_recorded_artifact(self.path, ROOT)
        self.assertTrue(result["valid"])
        self.assertEqual(self.run.snapshot_hash, result["snapshot_hash"])

    def test_missing_is_a_failure(self):
        with self.assertRaisesRegex(RecordedFeedbackError, "missing"):
            verify_recorded_artifact(self.path, ROOT)

    def test_content_tamper_fails_checksum(self):
        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        artifact["feedback"]["summary"] = "tampered"
        write_recorded_artifact(self.path, artifact)
        with self.assertRaisesRegex(RecordedFeedbackError, "checksum"):
            verify_recorded_artifact(self.path, ROOT)

    def test_snapshot_and_evidence_rebinding_fail_even_with_recomputed_artifact(self):
        from booklab.recorded_feedback import canonical_bytes
        import hashlib
        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        artifact["provenance"]["snapshot_hash"] = "0" * 64
        artifact.pop("artifact_sha256")
        artifact["artifact_sha256"] = hashlib.sha256(canonical_bytes(artifact)).hexdigest()
        write_recorded_artifact(self.path, artifact)
        with self.assertRaisesRegex(RecordedFeedbackError, "snapshot"):
            verify_recorded_artifact(self.path, ROOT)

        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        artifact["provenance"]["evidence_ids"] = artifact["provenance"]["evidence_ids"][:-1]
        artifact.pop("artifact_sha256")
        artifact["artifact_sha256"] = hashlib.sha256(canonical_bytes(artifact)).hexdigest()
        write_recorded_artifact(self.path, artifact)
        with self.assertRaisesRegex(RecordedFeedbackError, "evidence binding"):
            verify_recorded_artifact(self.path, ROOT)

    def test_sensitive_alias_and_mastery_partition_tampering_fail(self):
        from booklab.recorded_feedback import canonical_bytes
        import hashlib

        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        artifact["openai_api_key"] = "not-a-real-secret"
        artifact.pop("artifact_sha256")
        artifact["artifact_sha256"] = hashlib.sha256(canonical_bytes(artifact)).hexdigest()
        write_recorded_artifact(self.path, artifact)
        with self.assertRaisesRegex(RecordedFeedbackError, "forbidden"):
            verify_recorded_artifact(self.path, ROOT)

        artifact = build_recorded_artifact(self.feedback, self.lab.id, self.lab.version)
        artifact["feedback"]["unresolved_objectives"] = []
        artifact.pop("artifact_sha256")
        artifact["artifact_sha256"] = hashlib.sha256(canonical_bytes(artifact)).hexdigest()
        write_recorded_artifact(self.path, artifact)
        with self.assertRaisesRegex(RecordedFeedbackError, "mastery partition"):
            verify_recorded_artifact(self.path, ROOT)


if __name__ == "__main__": unittest.main()

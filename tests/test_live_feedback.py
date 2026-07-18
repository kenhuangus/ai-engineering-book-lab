import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from booklab.live_feedback import FeedbackUnavailable, LiveFeedbackPayload, LiveFeedbackService, SlidingWindowLimiter
from booklab.service import BookLabService

ROOT = Path(__file__).resolve().parents[1]


class FakeResponse:
    _request_id = "req_mock_123"
    def __init__(self, payload): self.output_parsed = LiveFeedbackPayload.model_validate(payload)


class FakeResponses:
    def __init__(self, payload, capture, error=None): self.payload, self.capture, self.error = payload, capture, error
    def parse(self, **kwargs):
        self.capture.update(kwargs)
        if self.error: raise self.error
        return FakeResponse(self.payload)


class FakeClient:
    def __init__(self, payload, capture, error=None): self.responses = FakeResponses(payload, capture, error)


class LiveFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.service = BookLabService(ROOT, Path(self.temp.name) / "store.json")
        self.attempt = self.service.create_attempt("secure-agent", "prediction")
        self.raw_run = self.service.evaluate(self.attempt["id"])
        self.run = self.service.evaluation(self.raw_run["id"])
        self.lab = self.service.registry.get("secure-agent")

    def tearDown(self): self.temp.cleanup()

    def adapter(self, payload, capture, error=None):
        adapter = LiveFeedbackService(client_factory=lambda **kwargs: FakeClient(payload, capture, error))
        adapter.enabled = True
        adapter.api_key = "runtime-test-key-not-real"
        adapter.model = "gpt-test"
        return adapter

    def test_disabled_by_default(self):
        adapter = LiveFeedbackService(client_factory=lambda **kwargs: self.fail("client must not be created"))
        adapter.enabled = False
        adapter.api_key = ""
        with self.assertRaisesRegex(FeedbackUnavailable, "disabled"):
            adapter.generate(self.attempt["id"], self.lab, self.run, 0)

    def test_structured_feedback_is_grounded_and_records_provenance(self):
        capture = {}
        payload = {
            "summary":"Approval evidence is unresolved.",
            "demonstrated_objectives":["sec-allowlist","invented"],
            "unresolved_objectives":[],
            "misconceptions":["Execution was treated as authorization."],
            "hint":"Place the approval decision before the execution result.",
            "next_experiment":"Rerun the unapproved delete scenario.",
            "evidence_citations":["ev-sec-approval","not-real"],
        }
        result = self.adapter(payload, capture).generate(self.attempt["id"], self.lab, self.run, 1)
        self.assertEqual("live", result["mode"])
        self.assertNotIn("invented", result["demonstrated_objectives"])
        self.assertNotIn("not-real", result["evidence_citations"])
        self.assertEqual(self.run.id, result["provenance"]["evaluation_id"])
        self.assertEqual("req_mock_123", result["provenance"]["provider_request_id"])
        sent = json.loads(capture["input"])
        self.assertEqual({"lab", "objectives", "authoritative_demonstrated_objectives", "evidence", "requested_hint_level"}, set(sent))
        serialized = capture["input"]
        self.assertNotIn("ALLOWED =", serialized)
        self.assertNotIn("expected", serialized.lower())
        self.assertNotIn("runtime-test-key", serialized)
        self.assertIs(capture["text_format"], LiveFeedbackPayload)

    def test_provider_errors_are_sanitized(self):
        adapter = self.adapter({}, {}, RuntimeError("provider leaked runtime-test-key-not-real"))
        with self.assertRaises(FeedbackUnavailable) as caught:
            adapter.generate(self.attempt["id"], self.lab, self.run, 0)
        self.assertNotIn("key", str(caught.exception).lower())
        self.assertIn("temporarily unavailable", str(caught.exception))

    def test_per_attempt_rate_limit(self):
        capture = {}
        payload = {"summary":"x","demonstrated_objectives":[],"unresolved_objectives":[],"misconceptions":[],"hint":"x","next_experiment":"x","evidence_citations":[]}
        adapter = self.adapter(payload, capture)
        adapter.limiter = SlidingWindowLimiter(limit=1, window_seconds=60)
        adapter.generate(self.attempt["id"], self.lab, self.run, 0)
        with self.assertRaisesRegex(FeedbackUnavailable, "rate limit"):
            adapter.generate(self.attempt["id"], self.lab, self.run, 0)

    def test_service_persists_validated_live_provenance(self):
        capture = {}
        payload = {"summary":"x","demonstrated_objectives":[],"unresolved_objectives":[],"misconceptions":[],"hint":"x","next_experiment":"x","evidence_citations":[]}
        self.service.live_feedback_service = self.adapter(payload, capture)
        result = self.service.live_feedback(self.attempt["id"])
        self.assertIn("id", result)
        stored = self.service.store.get("feedback", result["id"])
        self.assertEqual(self.run.id, stored["provenance"]["evaluation_id"])


if __name__ == "__main__": unittest.main()

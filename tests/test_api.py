import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import booklab.api as api_module
from booklab.service import BookLabService

ROOT = Path(__file__).resolve().parents[1]


class ApiBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.service = BookLabService(ROOT, Path(self.temp.name) / "store.json")
        self.patch = patch.object(api_module, "service", self.service)
        self.patch.start()
        api_module.app.state.rate.clear()
        self.client = TestClient(api_module.app)

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_streaming_request_limit_cannot_be_bypassed_without_content_length(self):
        def chunks():
            yield b"x" * 40_000
            yield b"x" * 30_000
        response = self.client.post("/api/v1/attempts", content=chunks(), headers={"Content-Type": "application/json"})
        self.assertEqual(413, response.status_code)

    def test_security_headers_and_health_disclose_seeded_boundary(self):
        self.service.hosted_seeded_only = True
        response = self.client.get("/healthz")
        self.assertEqual("seeded_only", response.json()["execution"])
        self.assertEqual("nosniff", response.headers["x-content-type-options"])
        self.assertIn("default-src 'self'", response.headers["content-security-policy"])
        self.assertEqual("no-store", response.headers["cache-control"])

    def test_hosted_api_rejects_custom_source_but_accepts_server_repair(self):
        self.service.hosted_seeded_only = True
        attempt = self.client.post("/api/v1/attempts", json={"lab_id": "secure-agent", "prediction": "unsafe"}).json()
        rejected = self.client.put(f"/api/v1/attempts/{attempt['id']}/files/solution.py",
                                   json={"source": "def handle(event): return {}"})
        self.assertEqual(422, rejected.status_code)
        repair = self.client.get("/api/v1/labs/secure-agent/demo-repair").json()["source"]
        accepted = self.client.put(f"/api/v1/attempts/{attempt['id']}/files/solution.py", json={"source": repair})
        self.assertEqual(200, accepted.status_code)
        metadata = self.client.get(f"/api/v1/attempts/{attempt['id']}/files").json()
        self.assertFalse(metadata["files"][0]["editable"])

    def test_attempts_are_scoped_to_an_httponly_session(self):
        created = self.client.post("/api/v1/attempts", json={"lab_id": "rag"})
        attempt_id = created.json()["id"]
        cookie = created.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        outsider = TestClient(api_module.app)
        self.assertEqual(404, outsider.get(f"/api/v1/attempts/{attempt_id}/files").status_code)

    def test_attempt_creation_is_rate_limited(self):
        for _ in range(30):
            self.assertEqual(201, self.client.post("/api/v1/attempts", json={"lab_id": "rag"}).status_code)
        blocked = self.client.post("/api/v1/attempts", json={"lab_id": "rag"})
        self.assertEqual(429, blocked.status_code)
        self.assertEqual("nosniff", blocked.headers["x-content-type-options"])

    def test_reset_deletes_only_named_attempt(self):
        first = self.client.post("/api/v1/attempts", json={"lab_id": "rag"}).json()
        second = self.client.post("/api/v1/attempts", json={"lab_id": "evaluation"}).json()
        response = self.client.post("/api/v1/demo/reset", json={"attempt_id": first["id"]})
        self.assertEqual(200, response.status_code)
        self.assertEqual(404, self.client.get(f"/api/v1/attempts/{first['id']}/files").status_code)
        self.assertEqual(200, self.client.get(f"/api/v1/attempts/{second['id']}/files").status_code)

    def test_live_feedback_has_client_budget_in_addition_to_attempt_budget(self):
        # Creating new opaque attempts must not reset the billable live-feedback
        # client budget.  The fifth request is still permitted; the sixth is not.
        for _ in range(5):
            attempt = self.client.post("/api/v1/attempts", json={"lab_id": "rag"}).json()
            self.service.evaluate(attempt["id"])
            response = self.client.post(f"/api/v1/attempts/{attempt['id']}/feedback/live")
            self.assertEqual(503, response.status_code)
        another = self.client.post("/api/v1/attempts", json={"lab_id": "rag"}).json()
        self.service.evaluate(another["id"])
        blocked = self.client.post(f"/api/v1/attempts/{another['id']}/feedback/live")
        self.assertEqual(429, blocked.status_code)
        self.assertIn("live feedback rate limit", blocked.json()["detail"])
        self.assertEqual("nosniff", blocked.headers["x-content-type-options"])
        self.assertEqual("no-store", blocked.headers["cache-control"])


if __name__ == "__main__":
    unittest.main()

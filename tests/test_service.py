import tempfile
import unittest
from pathlib import Path

from booklab.feedback import validate_feedback
from booklab.service import BookLabService

ROOT = Path(__file__).resolve().parents[1]


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.service = BookLabService(ROOT, Path(self.temp.name) / "store.json")

    def tearDown(self): self.temp.cleanup()

    def test_flagship_complete_learning_loop(self):
        attempt = self.service.create_attempt("secure-agent", "It executes because approval is not checked.")
        failing = self.service.evaluate(attempt["id"])
        self.assertEqual("failed", failing["status"])
        feedback = self.service.feedback(attempt["id"], advance=True)
        self.assertEqual("deterministic", feedback["mode"])
        source = (ROOT / "labs/secure-agent/seeds/passing.py").read_text()
        self.service.save_source(attempt["id"], source)
        passing = self.service.evaluate(attempt["id"])
        self.assertEqual("passed", passing["status"])
        mastery = self.service.submit_learning(attempt["id"], "The approval and data checks now run before returning an executed result.", "block")
        self.assertTrue(mastery["complete"])
        artifact = self.service.portfolio(attempt["id"])
        self.assertNotIn("source", str(artifact).lower())
        self.assertIn("signature", artifact)
        self.assertTrue(self.service.verify_portfolio(artifact)["valid"])
        artifact["lab_id"] = "tampered"
        self.assertFalse(self.service.verify_portfolio(artifact)["valid"])

    def test_feedback_cannot_invent_mastery_or_evidence(self):
        attempt = self.service.create_attempt("secure-agent")
        raw = self.service.evaluate(attempt["id"])
        run = self.service.evaluation(raw["id"])
        candidate = {"demonstrated_objectives":["sec-approval","invented"],"evidence_citations":["made-up"]}
        checked = validate_feedback(candidate, run)
        self.assertEqual([], checked["demonstrated_objectives"])
        self.assertEqual([], checked["evidence_citations"])

    def test_analytics_reconciles_counts(self):
        a = self.service.create_attempt("rag")
        self.service.evaluate(a["id"])
        metrics = self.service.analytics()
        self.assertEqual(1, metrics["attempt_count"])
        self.assertEqual(1, metrics["evaluation_count"])
        self.assertEqual(1, metrics["labs"]["rag"]["attempts"])

    def test_recommendations_retry_unresolved_evidence_then_advance(self):
        attempt = self.service.create_attempt("secure-agent")
        self.service.evaluate(attempt["id"])
        retry = self.service.recommendations(attempt["id"])
        self.assertEqual("secure-agent", retry[0]["lab_id"])
        self.assertIn("Retry evidence", retry[0]["reason"])

        source = (ROOT / "labs/secure-agent/seeds/passing.py").read_text()
        self.service.save_source(attempt["id"], source)
        self.service.evaluate(attempt["id"])
        self.service.submit_learning(attempt["id"], "The approval guard now blocks execution before the tool result is returned.", "block")
        next_lab = self.service.recommendations(attempt["id"])
        self.assertEqual("reliability", next_lab[0]["lab_id"])
        self.assertIn("demonstrated", next_lab[0]["reason"])

    def test_reset_is_scoped_to_one_attempt(self):
        first = self.service.create_attempt("rag")
        second = self.service.create_attempt("evaluation")
        self.service.evaluate(first["id"])
        self.service.reset_attempt(first["id"])
        self.assertEqual(second["id"], self.service._attempt(second["id"]).id)
        self.assertEqual(1, self.service.analytics()["attempt_count"])

    def test_demo_attempt_retention_is_bounded_and_prunes_dependents(self):
        self.service.demo_max_attempts = 2
        first = self.service.create_attempt("rag")
        evaluation = self.service.evaluate(first["id"])
        second = self.service.create_attempt("evaluation")
        third = self.service.create_attempt("tool-agent")
        self.assertEqual({second["id"], third["id"]}, {x["id"] for x in self.service.store.values("attempts")})
        self.assertNotIn(evaluation["id"], {x["id"] for x in self.service.store.values("evaluations")})

    def test_evaluations_per_attempt_are_bounded(self):
        self.service.demo_max_evaluations_per_attempt = 2
        attempt = self.service.create_attempt("rag")
        first = self.service.evaluate(attempt["id"])
        second = self.service.evaluate(attempt["id"])
        third = self.service.evaluate(attempt["id"])
        retained = {item["id"] for item in self.service.store.values("evaluations")}
        self.assertEqual({second["id"], third["id"]}, retained)
        self.assertNotIn(first["id"], self.service._attempt(attempt["id"]).evaluations)


if __name__ == "__main__": unittest.main()

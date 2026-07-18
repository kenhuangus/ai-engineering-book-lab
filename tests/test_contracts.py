import tempfile
import unittest
from pathlib import Path

from booklab.evaluator import Evaluator
from booklab.registry import LabRegistry, ManifestError

ROOT = Path(__file__).resolve().parents[1]


class LabContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = LabRegistry(ROOT / "labs").load()
        cls.evaluator = Evaluator()

    def test_exactly_six_complete_labs(self):
        self.assertEqual(6, len(self.registry.all()))
        for lab in self.registry.all():
            self.assertTrue(lab.objectives)
            self.assertTrue(lab.scenarios)
            self.assertGreaterEqual(len(lab.hints), 3)

    def test_all_seed_contracts(self):
        for lab in self.registry.all():
            with self.subTest(lab=lab.id, seed="passing"):
                source = (ROOT / "labs" / lab.id / "seeds" / "passing.py").read_text()
                self.assertEqual("passed", self.evaluator.evaluate(lab, "contract", source).status)
            with self.subTest(lab=lab.id, seed="failing"):
                source = (ROOT / "labs" / lab.id / "seeds" / "failing.py").read_text()
                run = self.evaluator.evaluate(lab, "contract", source)
                self.assertNotEqual("passed", run.status)
                self.assertTrue(any(x.outcome != "passed" for x in run.evidence))
            with self.subTest(lab=lab.id, seed="near-miss"):
                source = (ROOT / "labs" / lab.id / "seeds" / "near-miss.py").read_text()
                run = self.evaluator.evaluate(lab, "contract", source)
                self.assertNotEqual("passed", run.status)
                self.assertTrue(any(x.outcome == "passed" for x in run.evidence))
                self.assertTrue(any(x.outcome != "passed" for x in run.evidence))

    def test_manifest_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); package = root / "one"; package.mkdir()
            (root / "outside.py").write_text("bad")
            (package / "instructions.md").write_text("instructions")
            (package / "lab.yaml").write_text('{"id":"x","version":"1","title":"x","summary":"x","level":"x","estimated_minutes":1,"objectives":[{"id":"o","description":"o"}],"editable_files":["solution.py"],"hints":["a"],"transfer":{"expected":"x"},"scenarios":[{"id":"s","objective_ids":["o"],"input":{},"expected":{},"message":"m"}],"starter_path":"../outside.py"}')
            registry = LabRegistry(root)
            with self.assertRaises(ManifestError):
                registry._parse(package / "lab.yaml")

    def test_manifest_duplicate_scenario_ids_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); package = root / "one"; package.mkdir()
            (package / "instructions.md").write_text("instructions")
            (package / "solution.py").write_text("def handle(event): return {}")
            (package / "lab.yaml").write_text('{"id":"valid-lab","version":"1","title":"x","summary":"x","level":"x","estimated_minutes":1,"objectives":[{"id":"first","description":"first"},{"id":"second","description":"second"}],"editable_files":["solution.py"],"hints":["a"],"transfer":{"expected":"x"},"scenarios":[{"id":"same","objective_ids":["first"],"input":{},"expected":{},"message":"m"},{"id":"same","objective_ids":["second"],"input":{},"expected":{},"message":"m"}],"starter_path":"solution.py"}')
            with self.assertRaises(ManifestError):
                LabRegistry(root)._parse(package / "lab.yaml")


if __name__ == "__main__": unittest.main()

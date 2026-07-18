import base64
import tempfile
import time
import unittest
from pathlib import Path

from booklab.evaluator import Evaluator
from booklab.registry import LabRegistry
from booklab.snapshots import LocalSnapshotBroker, SnapshotError

ROOT = Path(__file__).resolve().parents[1]


class SecurityTests(unittest.TestCase):
    def test_snapshot_single_use_and_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            broker = LocalSnapshotBroker(Path(d), secret=b"x" * 32)
            token = broker.stage(b"print('ok')")
            data, digest = broker.consume(token)
            self.assertEqual(b"print('ok')", data)
            self.assertEqual(64, len(digest))
            with self.assertRaises(SnapshotError): broker.consume(token)

    def test_snapshot_tampering_and_size_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            broker = LocalSnapshotBroker(Path(d), secret=b"x" * 32, max_bytes=10)
            with self.assertRaises(SnapshotError): broker.stage(b"x" * 11)
            token = broker.stage(b"safe")
            payload, signature = token.split(".")
            changed = ("A" if payload[0] != "A" else "B") + payload[1:]
            with self.assertRaises(SnapshotError): broker.consume(changed + "." + signature)

    def test_snapshot_expiry(self):
        with tempfile.TemporaryDirectory() as d:
            broker = LocalSnapshotBroker(Path(d), secret=b"x" * 32)
            token = broker.stage(b"safe", ttl_seconds=1)
            time.sleep(1.1)
            with self.assertRaises(SnapshotError): broker.consume(token)
            self.assertEqual([], list(Path(d).glob("*.snapshot")))

    def test_runner_timeout_and_hash_mismatch(self):
        lab = LabRegistry(ROOT / "labs").load().get("secure-agent")
        run = Evaluator().evaluate(lab, "x", "def handle(event):\n while True: pass")
        self.assertEqual("error", run.status)
        with self.assertRaises(ValueError): Evaluator().evaluate(lab, "x", lab.starter, "0" * 64)

    def test_runner_rejects_host_access_primitives(self):
        lab = LabRegistry(ROOT / "labs").load().get("secure-agent")
        for source in [
            "import socket\ndef handle(event): return {}",
            "def handle(event):\n return open('/etc/passwd').read()",
            "def handle(event):\n return event.__class__",
            "def handle(event):\n return getattr(event, '__class__')",
        ]:
            with self.subTest(source=source):
                run = Evaluator().evaluate(lab, "x", source)
                self.assertEqual("error", run.status)

    def test_runner_has_only_data_transformation_builtins(self):
        lab = LabRegistry(ROOT / "labs").load().get("secure-agent")
        # `__import__` is deliberately absent from the child builtin table even
        # if an AST guard is accidentally weakened in a future change.
        source = "def handle(event):\n return __import__('os').environ"
        run = Evaluator().evaluate(lab, "x", source)
        self.assertEqual("error", run.status)

    def test_runner_caps_final_result_before_parent_capture(self):
        lab = LabRegistry(ROOT / "labs").load().get("secure-agent")
        source = "def handle(event):\n return {'value': 'x' * 20000}"
        run = Evaluator().evaluate(lab, "x", source)
        self.assertEqual("error", run.status)
        self.assertTrue(all(len(item.details.encode()) <= 16_000 for item in run.evidence))

    def test_hosted_mode_rejects_custom_source(self):
        from booklab.service import BookLabService
        with tempfile.TemporaryDirectory() as d:
            service = BookLabService(ROOT, Path(d) / "store.json")
            service.hosted_seeded_only = True
            attempt = service.create_attempt("secure-agent")
            with self.assertRaisesRegex(ValueError, "server-owned"):
                service.save_source(attempt["id"], "def handle(event): return {'status':'executed'}")
            # Exact package-owned starter and repair variants remain available.
            service.save_source(attempt["id"], service.registry.get("secure-agent").starter)


if __name__ == "__main__": unittest.main()

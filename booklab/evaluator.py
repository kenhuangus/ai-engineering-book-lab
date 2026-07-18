from __future__ import annotations

import hashlib
import hmac
import ast
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from .models import Evaluation, Evidence, Lab

MAX_SOURCE_BYTES = 32_000
MAX_OUTPUT_BYTES = 16_000


CHILD_RUNNER = r'''import contextlib,importlib.util,io,json,sys
class BoundedSink(io.TextIOBase):
 def __init__(self): self.n=0
 def write(self,s):
  self.n+=len(s.encode("utf-8"))
  if self.n>4096: raise RuntimeError("learner output limit exceeded")
  return len(s)
path,payload=sys.argv[1],json.loads(sys.argv[2])
spec=importlib.util.spec_from_file_location("learner_solution",path)
sink=BoundedSink()
module=importlib.util.module_from_spec(spec)
# Fixed labs need only data transformation primitives.  Supplying this small
# builtin set means an AST-policy bypass cannot recover filesystem, process,
# import, or environment access from the normal Python builtins table.
module.__dict__["__builtins__"]={"bool":bool,"dict":dict,"enumerate":enumerate,"float":float,"int":int,"isinstance":isinstance,"len":len,"list":list,"max":max,"min":min,"range":range,"set":set,"sorted":sorted,"str":str,"sum":sum,"tuple":tuple,"zip":zip}
with contextlib.redirect_stdout(sink),contextlib.redirect_stderr(sink):
 spec.loader.exec_module(module); result=module.handle(payload)
if not isinstance(result,dict): raise TypeError("handle() must return a dictionary")
encoded=json.dumps(result,sort_keys=True,separators=(",",":"))
if len(encoded.encode("utf-8"))>16384: raise RuntimeError("learner result limit exceeded")
print(encoded)
'''

DISALLOWED_CALLS = {
    "open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "help",
    "globals", "locals", "vars", "getattr", "setattr", "delattr", "hasattr", "dir",
    "type", "object", "super", "classmethod", "staticmethod",
}


class Evaluator:
    """Bounded local runner for fixed labs; production uses a no-secret Cloud Run Job."""

    def evaluate(self, lab: Lab, attempt_id: str, source: str, expected_snapshot_hash: str | None = None) -> Evaluation:
        encoded = source.encode("utf-8")
        if len(encoded) > MAX_SOURCE_BYTES:
            raise ValueError("source exceeds 32 KB")
        snapshot = hashlib.sha256(encoded).hexdigest()
        if expected_snapshot_hash and not hmac.compare_digest(snapshot, expected_snapshot_hash):
            raise ValueError("snapshot hash does not match evaluation request")
        started = time.monotonic()
        evidence: list[Evidence] = []
        policy_error = self._validate_source(source)
        if policy_error:
            evidence = [Evidence(f"ev-{s.id}", s.id, "error", list(s.objective_ids), s.message, details=policy_error) for s in lab.scenarios]
            return Evaluation(str(uuid.uuid4()), attempt_id, snapshot, "error", 1, evidence, [])
        with tempfile.TemporaryDirectory(prefix="booklab-") as temp:
            source_path = Path(temp) / "solution.py"
            source_path.write_text(source, encoding="utf-8")
            for scenario in lab.scenarios:
                outcome, detail = self._run(source_path, scenario.input, scenario.expected)
                evidence.append(Evidence(
                    evidence_id=f"ev-{scenario.id}", check_id=scenario.id, outcome=outcome,
                    objective_ids=list(scenario.objective_ids), message=scenario.message,
                    details=detail[:MAX_OUTPUT_BYTES],
                ))
        demonstrated = []
        for objective in lab.objectives:
            linked = [x for x in evidence if objective.id in x.objective_ids]
            if linked and all(x.outcome == "passed" for x in linked):
                demonstrated.append(objective.id)
        status = "passed" if len(demonstrated) == len(lab.objectives) else "failed"
        if evidence and all(x.outcome == "error" for x in evidence):
            status = "error"
        return Evaluation(
            id=str(uuid.uuid4()), attempt_id=attempt_id, snapshot_hash=snapshot, status=status,
            duration_ms=max(1, int((time.monotonic() - started) * 1000)), evidence=evidence,
            demonstrated_objectives=demonstrated,
        )

    def _run(self, source_path: Path, payload: dict, expected: dict) -> tuple[str, str]:
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"}
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", CHILD_RUNNER, str(source_path), json.dumps(payload)],
                cwd=source_path.parent, env=env, capture_output=True, text=True, timeout=2,
                preexec_fn=self._limits if os.name == "posix" else None,
            )
        except subprocess.TimeoutExpired:
            return "error", "Execution exceeded the 2 second limit."
        if proc.returncode:
            return "error", self._sanitize(proc.stderr or "Execution failed")
        try:
            actual = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return "error", "The solution did not return JSON-compatible output."
        if actual == expected:
            return "passed", f"Observed expected result: {json.dumps(actual, sort_keys=True)}"
        return "failed", f"Expected {json.dumps(expected, sort_keys=True)}; observed {json.dumps(actual, sort_keys=True)}"

    @staticmethod
    def _sanitize(text: str) -> str:
        lines = [line for line in text.splitlines() if "File \"" not in line]
        return "\n".join(lines)[-MAX_OUTPUT_BYTES:]

    @staticmethod
    def _validate_source(source: str) -> str | None:
        """Constrain fixed labs to pure computation; this is defense-in-depth, not an OS sandbox."""
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            return f"Syntax error on line {exc.lineno}."
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                return "Imports are not permitted in fixed release labs."
            if isinstance(node, ast.Name) and node.id.startswith("__"):
                return "Dunder access is not permitted."
            if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
                return "Dunder access is not permitted."
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in DISALLOWED_CALLS:
                return f"Call to {node.func.id} is not permitted."
        return None

    @staticmethod
    def _limits() -> None:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
        resource.setrlimit(resource.RLIMIT_AS, (128 * 1024 * 1024, 128 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024, 64 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
        if hasattr(resource, "RLIMIT_NPROC"):
            resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))

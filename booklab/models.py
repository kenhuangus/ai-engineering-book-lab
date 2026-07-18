from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class Objective:
    id: str
    description: str


@dataclass(frozen=True)
class Scenario:
    id: str
    objective_ids: tuple[str, ...]
    input: dict[str, Any]
    expected: dict[str, Any]
    message: str


@dataclass(frozen=True)
class Lab:
    id: str
    version: str
    title: str
    summary: str
    level: str
    estimated_minutes: int
    objectives: tuple[Objective, ...]
    prerequisites: tuple[str, ...]
    editable_files: tuple[str, ...]
    hints: tuple[str, ...]
    transfer: dict[str, Any]
    scenarios: tuple[Scenario, ...]
    instructions: str
    starter: str

    def public(self, include_workspace: bool = False) -> dict[str, Any]:
        value = asdict(self)
        value.pop("scenarios", None)
        if not include_workspace:
            value.pop("starter", None)
            value.pop("instructions", None)
        return value


@dataclass
class Evidence:
    evidence_id: str
    check_id: str
    outcome: Literal["passed", "failed", "error"]
    objective_ids: list[str]
    message: str
    source_location: str = "solution.py"
    details: str = ""


@dataclass
class Evaluation:
    id: str
    attempt_id: str
    snapshot_hash: str
    status: Literal["passed", "failed", "error"]
    duration_ms: int
    evidence: list[Evidence]
    demonstrated_objectives: list[str]

    def dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Attempt:
    id: str
    lab_id: str
    lab_version: str
    state: str
    prediction: str
    source: str
    created_at: str
    updated_at: str
    hint_level: int = 0
    explanation: str = ""
    transfer_answer: str = ""
    transfer_passed: bool | None = None
    evaluations: list[str] = field(default_factory=list)
    owner_id: str = ""

    def dict(self) -> dict[str, Any]:
        return asdict(self)

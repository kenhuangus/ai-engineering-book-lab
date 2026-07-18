from __future__ import annotations

import json
import re
from pathlib import Path

from .models import Lab, Objective, Scenario


class ManifestError(ValueError):
    pass


class LabRegistry:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self._labs: dict[str, Lab] = {}

    def load(self) -> "LabRegistry":
        loaded: dict[str, Lab] = {}
        for manifest_path in sorted(self.root.glob("*/lab.yaml")):
            lab = self._parse(manifest_path)
            if lab.id in loaded:
                raise ManifestError(f"duplicate lab id: {lab.id}")
            loaded[lab.id] = lab
        if len(loaded) != 6:
            raise ManifestError(f"release requires exactly six labs, found {len(loaded)}")
        self._labs = loaded
        return self

    def all(self) -> list[Lab]:
        return list(self._labs.values())

    def get(self, lab_id: str) -> Lab:
        try:
            return self._labs[lab_id]
        except KeyError as exc:
            raise KeyError(f"unknown lab: {lab_id}") from exc

    def _safe_read(self, base: Path, relative: str) -> str:
        target = (base / relative).resolve()
        if target != base.resolve() and base.resolve() not in target.parents:
            raise ManifestError("package path escapes lab root")
        if target.is_symlink() or not target.is_file():
            raise ManifestError(f"invalid package file: {relative}")
        return target.read_text(encoding="utf-8")

    def _parse(self, path: Path) -> Lab:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ManifestError(f"invalid manifest {path}: {exc}") from exc
        required = {"id", "version", "title", "summary", "level", "estimated_minutes", "objectives", "editable_files", "hints", "transfer", "scenarios"}
        missing = required - raw.keys()
        if missing:
            raise ManifestError(f"{path.name} missing {sorted(missing)}")
        if not isinstance(raw["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", raw["id"]):
            raise ManifestError(f"{path.name}: id must be a lowercase slug")
        if not isinstance(raw["version"], str) or not raw["version"].strip():
            raise ManifestError(f"{raw['id']}: version must be a nonempty string")
        if not isinstance(raw["objectives"], list) or not isinstance(raw["scenarios"], list) or not isinstance(raw["hints"], list):
            raise ManifestError(f"{raw['id']}: objectives, scenarios, and hints must be lists")
        objectives = tuple(Objective(str(x["id"]), str(x["description"])) for x in raw["objectives"])
        objective_ids = {x.id for x in objectives}
        if not objectives or len(objective_ids) != len(objectives) or any(not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", x.id) or not x.description.strip() for x in objectives):
            raise ManifestError(f"{raw['id']}: objectives must be unique and nonempty")
        scenarios = tuple(Scenario(str(x["id"]), tuple(x["objective_ids"]), x["input"], x["expected"], str(x["message"])) for x in raw["scenarios"])
        covered = {oid for scenario in scenarios for oid in scenario.objective_ids}
        scenario_ids = {x.id for x in scenarios}
        if not scenarios or covered != objective_ids or len(scenario_ids) != len(scenarios):
            raise ManifestError(f"{raw['id']}: scenarios must cover every objective")
        if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", s.id) or not s.objective_ids or not isinstance(s.input, dict) or not isinstance(s.expected, dict) or not s.message.strip() or set(s.objective_ids) - objective_ids for s in scenarios):
            raise ManifestError(f"{raw['id']}: scenario references unknown objective")
        if not raw["hints"] or any(not isinstance(hint, str) or not hint.strip() for hint in raw["hints"]):
            raise ManifestError(f"{raw['id']}: hints must be nonempty strings")
        base = path.parent
        return Lab(
            id=str(raw["id"]), version=str(raw["version"]), title=str(raw["title"]),
            summary=str(raw["summary"]), level=str(raw["level"]), estimated_minutes=int(raw["estimated_minutes"]),
            objectives=objectives, prerequisites=tuple(raw.get("prerequisites", [])),
            editable_files=tuple(raw["editable_files"]), hints=tuple(raw["hints"]), transfer=raw["transfer"],
            scenarios=scenarios, instructions=self._safe_read(base, raw.get("instructions_path", "instructions.md")),
            starter=self._safe_read(base, raw.get("starter_path", "starter/solution.py")),
        )

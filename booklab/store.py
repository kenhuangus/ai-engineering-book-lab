from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class JsonStore:
    """Small durable store for local/demo use. Cloud SQL replaces it in hosted production."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()
        self.data: dict[str, dict[str, Any]] = {"attempts": {}, "evaluations": {}, "feedback": {}}
        if path.exists():
            self.data = json.loads(path.read_text(encoding="utf-8"))

    def put(self, collection: str, key: str, value: dict[str, Any]) -> None:
        with self.lock:
            self.data.setdefault(collection, {})[key] = value
            self._write_locked()

    def _write_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        temp.replace(self.path)

    def get(self, collection: str, key: str) -> dict[str, Any]:
        with self.lock:
            return dict(self.data[collection][key])

    def values(self, collection: str) -> list[dict[str, Any]]:
        with self.lock:
            return [dict(x) for x in self.data.get(collection, {}).values()]

    def clear(self) -> None:
        with self.lock:
            self.data = {"attempts": {}, "evaluations": {}, "feedback": {}}
            if self.path.exists():
                self.path.unlink()

    def delete(self, collection: str, key: str) -> None:
        with self.lock:
            self.data.get(collection, {}).pop(key, None)
            self._write_locked()

    def prune_attempts(self, cutoff: str, max_attempts: int) -> list[str]:
        """Atomically evict expired/old demo attempts and their dependent data."""
        with self.lock:
            attempts = self.data.setdefault("attempts", {})
            ordered = sorted(attempts.values(), key=lambda item: str(item.get("updated_at", "")), reverse=True)
            eligible = [item for item in ordered if str(item.get("updated_at", "")) >= cutoff]
            # Preserve only the newest bounded subset after applying the TTL.
            retained = {str(item["id"]) for item in eligible[:max_attempts]}
            removed = [str(key) for key in attempts if str(key) not in retained]
            if not removed:
                return []
            removed_set = set(removed)
            self.data["attempts"] = {key: value for key, value in attempts.items() if str(key) in retained}
            self.data["evaluations"] = {
                key: value for key, value in self.data.get("evaluations", {}).items()
                if str(value.get("attempt_id", "")) not in removed_set
            }
            self.data["feedback"] = {
                key: value for key, value in self.data.get("feedback", {}).items()
                if str(value.get("attempt_id", "")) not in removed_set
            }
            self._write_locked()
            return removed

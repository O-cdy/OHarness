"""JSON persistence for the local control plane. Secrets stay in secrets.json."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def default_data_dir(root: Path) -> Path:
    return root / ".oharness" / "platform"


class Store:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def path(self, name: str) -> Path:
        return self.data_dir / name

    def read_json(self, name: str, fallback: Any) -> Any:
        path = self.path(name)
        if not path.is_file():
            return fallback
        return json.loads(path.read_text(encoding="utf-8"))

    def write_json(self, name: str, payload: Any) -> None:
        path = self.path(name)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def append_jsonl(self, name: str, payload: dict) -> None:
        path = self.path(name)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def read_jsonl(self, name: str) -> list[dict]:
        path = self.path(name)
        if not path.is_file():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def secrets(self) -> dict:
        data = self.read_json("secrets.json", {"ai": {}, "notify": {}})
        if not isinstance(data, dict):
            return {"ai": {}, "notify": {}}
        data.setdefault("ai", {})
        data.setdefault("notify", {})
        return data

    def write_secrets(self, payload: dict) -> None:
        self.write_json("secrets.json", payload)
        path = self.path("secrets.json")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass

    def token_path(self) -> Path:
        return self.path("session.token")

"""Minimal stdlib client for later product hot-plug."""

from __future__ import annotations

import json
import urllib.error
import urllib.request


class PlatformClient:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/")
        self.token = token

    def request(self, method: str, path: str, payload: dict | None = None, timeout: float = 8) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self.base_url + path, data=data, method=method)
        request.add_header("Authorization", "Bearer " + self.token)
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {"detail": raw}
            if not isinstance(parsed, dict):
                parsed = {"detail": raw}
            parsed.setdefault("ok", False)
            parsed.setdefault("status", int(exc.code))
            raise PlatformClientError(int(exc.code), parsed) from exc

    def health(self) -> dict:
        request = urllib.request.Request(self.base_url + "/api/v1/health", method="GET")
        with urllib.request.urlopen(request, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def list_providers(self) -> dict:
        return self.request("GET", "/api/v1/ai/providers")

    def discover_models(self, provider_id: str) -> dict:
        return self.request("POST", f"/api/v1/ai/providers/{provider_id}/discover-models", {})

    def chat_completions(self, payload: dict, timeout: float = 60) -> dict:
        return self.request("POST", "/api/v1/ai/chat/completions", payload, timeout=timeout)


class PlatformClientError(RuntimeError):
    def __init__(self, status: int, payload: dict):
        super().__init__(str(payload.get("detail") or f"HTTP {status}"))
        self.status = status
        self.payload = payload

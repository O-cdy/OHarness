"""HTTP control plane bound to 127.0.0.1."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import ai_gateway, notify
from .auth import bearer_token, token_matches
from .store import Store


def allowed_origin(origin: str | None) -> str:
    if not origin or origin == "null":
        return "null"
    if origin.startswith("http://127.0.0.1") or origin.startswith("http://localhost"):
        return origin
    return "null"


class ControlPlaneServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], store: Store, token: str):
        super().__init__(address, ControlPlaneHandler)
        self.store = store
        self.token = token


class ControlPlaneHandler(BaseHTTPRequestHandler):
    server: ControlPlaneServer

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _origin(self) -> str:
        return allowed_origin(self.headers.get("Origin"))

    def _send(self, status: int, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", self._origin())
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def _authorized(self) -> bool:
        given = bearer_token(self.headers.get("Authorization"))
        return token_matches(self.server.token, given)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(204, {})

    def do_GET(self) -> None:  # noqa: N802
        self._dispatch("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._dispatch("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._dispatch("PUT")

    def do_DELETE(self) -> None:  # noqa: N802
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/v1/health" and method == "GET":
            self._send(200, {"ok": True, "service": "oh_platform"})
            return
        if not path.startswith("/api/v1/"):
            self._send(404, {"detail": "not found"})
            return
        if not self._authorized():
            self._send(401, {"detail": "unauthorized"})
            return
        try:
            self._route(method, path)
        except (ai_gateway.GatewayError, notify.NotifyError) as exc:
            self._send(400, {"detail": str(exc)})
        except json.JSONDecodeError:
            self._send(400, {"detail": "invalid json"})

    def _route(self, method: str, path: str) -> None:
        store = self.server.store
        if path == "/api/v1/ai/providers" and method == "GET":
            self._send(200, {"items": ai_gateway.list_providers(store)})
            return
        if path == "/api/v1/ai/providers" and method == "POST":
            self._send(200, ai_gateway.upsert_provider(store, self._read_json()))
            return
        if path == "/api/v1/ai/providers/discover-models" and method == "POST":
            self._send(200, ai_gateway.discover_models_unsaved(store, self._read_json()))
            return
        if path.startswith("/api/v1/ai/providers/") and path.endswith("/discover-models") and method == "POST":
            provider_id = path[len("/api/v1/ai/providers/") : -len("/discover-models")]
            self._send(200, ai_gateway.discover_models_for_saved(store, provider_id, self._read_json()))
            return
        if path.startswith("/api/v1/ai/providers/") and path.endswith("/probe") and method == "POST":
            provider_id = path[len("/api/v1/ai/providers/") : -len("/probe")]
            self._send(200, ai_gateway.probe_provider(store, provider_id))
            return
        if path.startswith("/api/v1/ai/providers/"):
            provider_id = path[len("/api/v1/ai/providers/") :]
            if "/" in provider_id:
                self._send(404, {"detail": "not found"})
                return
            if method == "PUT":
                self._send(200, ai_gateway.upsert_provider(store, self._read_json(), provider_id))
                return
            if method == "DELETE":
                ai_gateway.delete_provider(store, provider_id)
                self._send(200, {"ok": True})
                return
        if path == "/api/v1/ai/chat/completions" and method == "POST":
            status, body = ai_gateway.chat_completions(store, self._read_json())
            self._send(status, body)
            return
        if path == "/api/v1/ai/usage" and method == "GET":
            self._send(200, ai_gateway.list_usage(store))
            return
        if path == "/api/v1/ai/usage" and method == "POST":
            self._send(200, ai_gateway.record_usage(store, self._read_json()))
            return
        if path == "/api/v1/notify/channels" and method == "GET":
            self._send(200, {"items": notify.list_channels(store)})
            return
        if path == "/api/v1/notify/channels" and method == "POST":
            self._send(200, notify.upsert_channel(store, self._read_json()))
            return
        if path.startswith("/api/v1/notify/channels/") and path.endswith("/test") and method == "POST":
            channel_id = path[len("/api/v1/notify/channels/") : -len("/test")]
            body = self._read_json()
            body["channel_id"] = channel_id
            body.setdefault("idempotency_key", "test-" + channel_id)
            body.setdefault("text", "test")
            self._send(200, notify.send_event(store, body, test=True))
            return
        if path.startswith("/api/v1/notify/channels/"):
            channel_id = path[len("/api/v1/notify/channels/") :]
            if method == "PUT":
                self._send(200, notify.upsert_channel(store, self._read_json(), channel_id))
                return
            if method == "DELETE":
                notify.delete_channel(store, channel_id)
                self._send(200, {"ok": True})
                return
        if path == "/api/v1/notify/send" and method == "POST":
            self._send(200, notify.send_event(store, self._read_json()))
            return
        if path == "/api/v1/notify/audit" and method == "GET":
            self._send(200, {"items": notify.list_audit(store)})
            return
        self._send(404, {"detail": "not found"})


def serve(host: str, port: int, store: Store, token: str) -> ControlPlaneServer:
    return ControlPlaneServer((host, port), store, token)

from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from oh_platform import ai_gateway
from oh_platform.ai_gateway import host_bypasses_proxy, join_openai_url
from oh_platform.auth import load_or_create_token
from oh_platform.client import PlatformClient
from oh_platform.notify import backoff_delay, send_event, upsert_channel
from oh_platform.server import serve
from oh_platform.store import Store

ROOT = Path(__file__).resolve().parents[3]
RUNTIME_JS = ROOT / ".oharness" / "runtime.js"


class MockHandler(BaseHTTPRequestHandler):
    hits = []

    def log_message(self, format, *args):  # noqa: A003
        return

    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or "0")
        body = self.rfile.read(length)
        MockHandler.hits.append(body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')


def start_mock():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def start_plane(tmp_path: Path):
    store = Store(tmp_path / "data")
    token = load_or_create_token(store.token_path())
    httpd = serve("127.0.0.1", 0, store, token)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, token


def call(httpd, method, path, token=None, payload=None, origin=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(f"http://127.0.0.1:{httpd.server_address[1]}{path}", data=data, method=method)
    if token:
        request.add_header("Authorization", "Bearer " + token)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if origin is not None:
        request.add_header("Origin", origin)
    try:
        with urlopen(request, timeout=5) as resp:
            body = resp.read().decode("utf-8")
            parsed = json.loads(body) if body else {}
            return resp.status, parsed, dict(resp.headers)
    except HTTPError as exc:
        body = exc.read().decode("utf-8")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"detail": body}
        return exc.code, parsed, dict(exc.headers)


def test_health_open_and_auth_required(tmp_path):
    httpd, token = start_plane(tmp_path)
    try:
        status, body, _headers = call(httpd, "GET", "/api/v1/health")
        assert status == 200 and body["ok"] is True
        status, body, _headers = call(httpd, "GET", "/api/v1/ai/providers")
        assert status == 401
        status, body, _headers = call(httpd, "GET", "/api/v1/ai/providers", token=token)
        assert status == 200 and body["items"] == []
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_provider_secret_is_write_only_and_probe_allows_http(tmp_path):
    mock = start_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/"
        status, created, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={"id": "demo", "name": "Demo", "base_url": mock_url, "api_key": "secret-value"},
        )
        assert status == 200
        assert created["has_key"] is True
        assert created["key_tail"] == "****alue"
        assert "secret-value" not in json.dumps(created)
        status, listed, _headers = call(httpd, "GET", "/api/v1/ai/providers", token=token)
        assert listed["items"][0]["has_key"] is True
        assert "api_key" not in listed["items"][0]
        status, probed, _headers = call(httpd, "POST", "/api/v1/ai/providers/demo/probe", token=token, payload={})
        assert status == 200 and probed["ok"] is True
        status, rejected, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={"id": "bad", "base_url": "file:///tmp/x"},
        )
        assert status == 400
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_notify_idempotent_and_rejects_non_http(tmp_path):
    MockHandler.hits = []
    mock = start_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/hook"
        status, channel, _headers = call(
            httpd,
            "POST",
            "/api/v1/notify/channels",
            token=token,
            payload={"id": "hook", "kind": "webhook", "url": mock_url, "secret": "chan-secret"},
        )
        assert status == 200 and channel["has_secret"] is True
        assert channel["has_url"] is True
        assert "url" not in channel
        assert mock_url not in json.dumps(channel)
        assert "chan-secret" not in json.dumps(channel)
        payload = {"channel_id": "hook", "idempotency_key": "evt-1", "text": "hello"}
        status, first, _headers = call(httpd, "POST", "/api/v1/notify/send", token=token, payload=payload)
        status2, second, _headers = call(httpd, "POST", "/api/v1/notify/send", token=token, payload=payload)
        assert first["ok"] is True and second["duplicate"] is True
        assert len(MockHandler.hits) == 1
        status, audit, _headers = call(httpd, "GET", "/api/v1/notify/audit", token=token)
        assert any(item.get("idempotency_key") == "evt-1" for item in audit["items"])
        assert "chan-secret" not in json.dumps(audit)
        status, rejected, _headers = call(
            httpd,
            "POST",
            "/api/v1/notify/channels",
            token=token,
            payload={"id": "bad", "kind": "webhook", "url": "javascript:alert(1)"},
        )
        assert status == 400
        status, tested, _headers = call(httpd, "POST", "/api/v1/notify/channels/hook/test", token=token, payload={})
        assert status == 200 and tested["test"] is True
        status, listed, _headers = call(httpd, "GET", "/api/v1/notify/channels", token=token)
        assert status == 200
        assert mock_url not in json.dumps(listed)
        assert all("url" not in item for item in listed["items"])
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def header_value(headers: dict, name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name.lower():
            return str(value)
    return ""


def test_cors_null_origin_preflight_and_headers(tmp_path):
    httpd, token = start_plane(tmp_path)
    try:
        status, _body, headers = call(httpd, "OPTIONS", "/api/v1/ai/providers", origin="null")
        assert status == 204
        assert header_value(headers, "Access-Control-Allow-Origin") == "null"
        assert "Authorization" in header_value(headers, "Access-Control-Allow-Headers")
        status, body, headers = call(httpd, "GET", "/api/v1/health", origin="null")
        assert status == 200 and body["ok"] is True
        assert header_value(headers, "Access-Control-Allow-Origin") == "null"
        status, _body, headers = call(httpd, "GET", "/api/v1/ai/providers", token=token, origin="null")
        assert status == 200
        assert header_value(headers, "Access-Control-Allow-Origin") == "null"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_missing_and_wrong_token_are_unauthorized(tmp_path):
    httpd, token = start_plane(tmp_path)
    try:
        for method, path, payload in (
            ("GET", "/api/v1/ai/providers", None),
            ("POST", "/api/v1/notify/channels", {"id": "x", "kind": "webhook", "url": "http://127.0.0.1/"}),
            ("GET", "/api/v1/ai/usage", None),
            ("POST", "/api/v1/ai/usage", {"product_id": "news"}),
        ):
            status, _body, _headers = call(httpd, method, path, payload=payload)
            assert status == 401
            status, _body, _headers = call(httpd, method, path, token="wrong-token", payload=payload)
            assert status == 401
        status, _body, _headers = call(httpd, "GET", "/api/v1/ai/providers", token=token)
        assert status == 200
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_channel_update_keeps_url_and_legacy_secret(tmp_path):
    mock = start_mock()
    httpd, token = start_plane(tmp_path)
    store = Store(tmp_path / "data")
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/hook"
        status, created, _headers = call(
            httpd,
            "POST",
            "/api/v1/notify/channels",
            token=token,
            payload={"id": "hook", "kind": "webhook", "url": mock_url, "secret": "chan-secret"},
        )
        assert status == 200 and created["has_url"] is True
        status, updated, _headers = call(
            httpd,
            "PUT",
            "/api/v1/notify/channels/hook",
            token=token,
            payload={"name": "Hook 2", "kind": "webhook"},
        )
        assert status == 200
        assert updated["name"] == "Hook 2"
        assert updated["has_url"] is True
        assert updated["has_secret"] is True
        assert mock_url not in json.dumps(updated)
        store.write_json(
            "notify_channels.json",
            [{"id": "legacy", "name": "Legacy", "kind": "webhook", "url": mock_url}],
        )
        secrets = store.secrets()
        secrets["notify"]["legacy"] = "old-secret"
        store.write_secrets(secrets)
        status, listed, _headers = call(httpd, "GET", "/api/v1/notify/channels", token=token)
        legacy = next(item for item in listed["items"] if item["id"] == "legacy")
        assert legacy["has_secret"] is True
        assert legacy["has_url"] is True
        assert mock_url not in json.dumps(listed)
        status, sent, _headers = call(
            httpd,
            "POST",
            "/api/v1/notify/send",
            token=token,
            payload={"channel_id": "legacy", "idempotency_key": "legacy-1", "text": "hello"},
        )
        assert status == 200 and sent["ok"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_usage_summary_and_by_product(tmp_path):
    httpd, token = start_plane(tmp_path)
    try:
        status, first, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/usage",
            token=token,
            payload={
                "id": "demo",
                "product_id": "news",
                "model": "demo-model",
                "prompt_tokens": 3,
                "completion_tokens": 5,
                "latency_ms": 12,
                "ok": True,
            },
        )
        assert status == 200
        assert first["product_id"] == "news"
        assert first["total_tokens"] == 8
        status, second, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/usage",
            token=token,
            payload={"id": "demo", "ok": False, "prompt_tokens": 1, "completion_tokens": 1},
        )
        assert status == 200 and second["product_id"] == "unknown"
        status, usage, _headers = call(httpd, "GET", "/api/v1/ai/usage", token=token)
        assert status == 200
        assert usage["summary"]["requests"] == 2
        assert usage["summary"]["ok"] == 1
        assert usage["summary"]["total_tokens"] == 10
        assert usage["by_product"]["news"]["requests"] == 1
        assert usage["by_product"]["unknown"]["total_tokens"] == 2
        assert usage["items"][0]["model"] == "demo-model"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_backoff_skips_sleep_after_last_attempt(tmp_path):
    store = Store(tmp_path / "data")
    upsert_channel(
        store,
        {"id": "dead", "kind": "webhook", "url": "http://127.0.0.1:1/", "secret": "x"},
    )
    delays = []
    row = send_event(
        store,
        {"channel_id": "dead", "idempotency_key": "dead-1", "text": "nope"},
        sleep_fn=delays.append,
    )
    assert row["ok"] is False
    assert delays == [backoff_delay(1), backoff_delay(2)]
    assert len(delays) == 2


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def test_custom_data_dir_does_not_rewrite_runtime_js(tmp_path):
    before = RUNTIME_JS.read_text(encoding="utf-8") if RUNTIME_JS.is_file() else None
    before_mtime = RUNTIME_JS.stat().st_mtime if RUNTIME_JS.is_file() else None
    port = _free_port()
    proc = subprocess.Popen(
        [
            sys.executable,
            "-B",
            str(ROOT / "services" / "control-plane" / "run.py"),
            "--data-dir",
            str(tmp_path / "isolated"),
            "--port",
            str(port),
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        ready = False
        for _ in range(40):
            if proc.poll() is not None:
                err = (proc.stderr.read() or b"").decode("utf-8", "replace")
                raise AssertionError("control plane failed to start: " + err)
            try:
                with urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=0.4) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except OSError:
                time.sleep(0.1)
        assert ready
        after = RUNTIME_JS.read_text(encoding="utf-8") if RUNTIME_JS.is_file() else None
        after_mtime = RUNTIME_JS.stat().st_mtime if RUNTIME_JS.is_file() else None
        assert after == before
        assert after_mtime == before_mtime
        isolated_token = tmp_path / "isolated" / "session.token"
        assert isolated_token.is_file()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


class GatewayMock(BaseHTTPRequestHandler):
    hits = []
    chat_delay = 0
    chat_status = 200
    models_status = 200
    expected_key = "secret-value"

    def log_message(self, format, *args):  # noqa: A003
        return

    def _auth_ok(self) -> bool:
        header = self.headers.get("Authorization") or ""
        return header == "Bearer " + self.expected_key

    def do_GET(self):  # noqa: N802
        GatewayMock.hits.append(("GET", self.path, self.headers.get("Authorization") or ""))
        if self.path.rstrip("/").endswith("/models"):
            if not self._auth_ok() or GatewayMock.models_status in {401, 403}:
                self.send_response(GatewayMock.models_status if GatewayMock.models_status != 200 else 401)
                self.end_headers()
                self.wfile.write(b'{"error":"unauthorized"}')
                return
            body = json.dumps({"data": [{"id": "demo-model"}, {"id": "demo-model-2"}]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length)
        GatewayMock.hits.append(("POST", self.path, self.headers.get("Authorization") or "", raw))
        if GatewayMock.chat_delay:
            time.sleep(GatewayMock.chat_delay)
        if not self._auth_ok() or GatewayMock.chat_status >= 400:
            status = GatewayMock.chat_status if GatewayMock.chat_status >= 400 else 401
            self.send_response(status)
            self.end_headers()
            self.wfile.write(b'{"error":"upstream"}')
            return
        body = {
            "id": "chat-1",
            "choices": [{"message": {"role": "assistant", "content": "ok"}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 5, "total_tokens": 8},
        }
        payload = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)


def start_gateway_mock():
    GatewayMock.hits = []
    GatewayMock.chat_delay = 0
    GatewayMock.chat_status = 200
    GatewayMock.models_status = 200
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), GatewayMock)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def test_join_openai_url_handles_slash_and_versions():
    assert join_openai_url("https://host/v1", "models") == "https://host/v1/models"
    assert join_openai_url("https://host/v1/", "models") == "https://host/v1/models"
    assert join_openai_url("https://host", "chat/completions") == "https://host/v1/chat/completions"
    assert join_openai_url("https://host/api/paas/v4", "models") == "https://host/api/paas/v4/models"
    assert join_openai_url("https://host/v1/models", "models") == "https://host/v1/models"
    assert join_openai_url("https://host/v1/chat/completions", "chat/completions") == "https://host/v1/chat/completions"
    assert "/v1/v1/" not in join_openai_url("https://host/v1/", "models")


def test_legacy_model_field_normalizes_on_read(tmp_path):
    httpd, token = start_plane(tmp_path)
    store = Store(tmp_path / "data")
    try:
        store.write_json(
            "ai_providers.json",
            [{"id": "legacy", "name": "Legacy", "base_url": "https://example.test/v1", "model": "old-model"}],
        )
        status, listed, _headers = call(httpd, "GET", "/api/v1/ai/providers", token=token)
        assert status == 200
        item = listed["items"][0]
        assert item["models"] == ["old-model"]
        assert item["default_model"] == "old-model"
        assert item["model"] == "old-model"
        assert "api_key" not in item
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_saved_discover_ignores_body_base_url_and_hides_key(tmp_path):
    mock = start_gateway_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/v1"
        status, created, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={
                "id": "demo",
                "name": "Demo",
                "base_url": mock_url,
                "models": ["demo-model"],
                "default_model": "demo-model",
                "api_key": "secret-value",
            },
        )
        assert status == 200
        assert created["models"] == ["demo-model"]
        GatewayMock.hits = []
        status, found, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers/demo/discover-models",
            token=token,
            payload={"base_url": "http://127.0.0.1:1/v1", "api_key": "other-secret"},
        )
        assert status == 200 and found["ok"] is True
        assert found["models"] == ["demo-model", "demo-model-2"]
        blob = json.dumps(found)
        assert "secret-value" not in blob
        assert "other-secret" not in blob
        assert any(item[0] == "GET" and str(item[1]).endswith("/models") for item in GatewayMock.hits)
        assert all(item[2] == "Bearer secret-value" for item in GatewayMock.hits if item[0] == "GET")
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_unsaved_discover_does_not_persist_and_401_is_not_ok(tmp_path):
    mock = start_gateway_mock()
    httpd, token = start_plane(tmp_path)
    store = Store(tmp_path / "data")
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}"
        GatewayMock.models_status = 401
        status, found, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers/discover-models",
            token=token,
            payload={"base_url": mock_url, "api_key": "typed-secret"},
        )
        assert status == 200
        assert found["ok"] is False
        assert found["status"] == 401
        blob = json.dumps(found)
        assert "typed-secret" not in blob
        assert store.read_json("ai_providers.json", []) == []
        secrets = store.secrets()
        assert "typed-secret" not in json.dumps(secrets)
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_probe_treats_401_as_failure(tmp_path):
    class Unauthorized(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A003
            return

        def do_GET(self):  # noqa: N802
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b"nope")

    mock = ThreadingHTTPServer(("127.0.0.1", 0), Unauthorized)
    thread = threading.Thread(target=mock.serve_forever, daemon=True)
    thread.start()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/"
        call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={"id": "demo", "base_url": mock_url, "api_key": "secret-value", "model": "demo-model"},
        )
        status, probed, _headers = call(httpd, "POST", "/api/v1/ai/providers/demo/probe", token=token, payload={})
        assert status == 200
        assert probed["ok"] is False
        assert probed["status"] == 401
        assert "secret-value" not in json.dumps(probed)
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_chat_proxy_records_usage_and_redacts_upstream_errors(tmp_path):
    mock = start_gateway_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/v1/"
        call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={
                "id": "demo",
                "base_url": mock_url,
                "models": ["demo-model"],
                "default_model": "demo-model",
                "api_key": "secret-value",
            },
        )
        status, body, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/chat/completions",
            token=token,
            payload={
                "provider_id": "demo",
                "product_id": "news",
                "model": "demo-model",
                "messages": [{"role": "user", "content": "hi"}],
            },
        )
        assert status == 200
        assert body["choices"][0]["message"]["content"] == "ok"
        assert "secret-value" not in json.dumps(body)
        posted = [item for item in GatewayMock.hits if item[0] == "POST"]
        assert posted and posted[-1][1].endswith("/chat/completions")
        assert posted[-1][2] == "Bearer secret-value"
        status, usage, _headers = call(httpd, "GET", "/api/v1/ai/usage", token=token)
        chat_rows = [item for item in usage["items"] if item.get("kind") == "chat"]
        assert chat_rows
        assert chat_rows[-1]["product_id"] == "news"
        assert chat_rows[-1]["model"] == "demo-model"
        assert chat_rows[-1]["total_tokens"] == 8
        assert chat_rows[-1]["latency_ms"] >= 0
        assert "secret-value" not in json.dumps(usage)
        GatewayMock.chat_status = 429
        status, failed, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/chat/completions",
            token=token,
            payload={"provider_id": "demo", "product_id": "news", "messages": []},
        )
        assert status == 429
        assert failed["ok"] is False
        assert "secret-value" not in json.dumps(failed)
        status, usage, _headers = call(httpd, "GET", "/api/v1/ai/usage", token=token)
        last = [item for item in usage["items"] if item.get("kind") == "chat"][-1]
        assert last["ok"] is False and last["status"] == 429
        assert "secret-value" not in json.dumps(last)
        client = PlatformClient(f"http://127.0.0.1:{httpd.server_address[1]}", token)
        listed = client.list_providers()
        assert listed["items"][0]["id"] == "demo"
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_slow_chat_does_not_block_health(tmp_path):
    mock = start_gateway_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/v1"
        call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={"id": "demo", "base_url": mock_url, "model": "demo-model", "api_key": "secret-value"},
        )
        GatewayMock.chat_delay = 1.2
        outcome = {}

        def run_chat():
            outcome["result"] = call(
                httpd,
                "POST",
                "/api/v1/ai/chat/completions",
                token=token,
                payload={"provider_id": "demo", "product_id": "news", "messages": []},
            )

        worker = threading.Thread(target=run_chat)
        worker.start()
        time.sleep(0.15)
        started = time.perf_counter()
        status, body, _headers = call(httpd, "GET", "/api/v1/health")
        elapsed = time.perf_counter() - started
        worker.join(timeout=5)
        assert status == 200 and body["ok"] is True
        assert elapsed < 0.8
        assert outcome["result"][0] == 200
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


def test_private_and_loopback_hosts_bypass_proxy():
    assert host_bypasses_proxy("http://192.168.1.120:8020/v1") is True
    assert host_bypasses_proxy("http://127.0.0.1:8790/api/v1/health") is True
    assert host_bypasses_proxy("http://localhost:8020/v1") is True
    assert host_bypasses_proxy("https://agi-newapi.bluetti.com/v1") is False
    assert host_bypasses_proxy("https://8.8.8.8/v1") is False


def test_private_http_json_uses_empty_proxy_handler(monkeypatch):
    mock = start_gateway_mock()
    seen = []
    real_build = urllib.request.build_opener

    def wrapped(*handlers):
        seen.append(handlers)
        return real_build(*handlers)

    monkeypatch.setattr(ai_gateway.urllib.request, "build_opener", wrapped)
    try:
        url = f"http://127.0.0.1:{mock.server_address[1]}/v1/models"
        status, body, detail = ai_gateway._http_json(url, method="GET", api_key="secret-value")
        assert status == 200
        assert detail == ""
        assert isinstance(body, dict)
        assert seen
        assert any(
            isinstance(handler, urllib.request.ProxyHandler) and handler.proxies == {}
            for handlers in seen
            for handler in handlers
        )
    finally:
        mock.shutdown()
        mock.server_close()


def test_public_http_json_keeps_default_proxy(monkeypatch):
    called = {"urlopen": 0, "build": 0}

    def fake_urlopen(request, timeout=0):
        called["urlopen"] += 1
        raise urllib.error.URLError("stop")

    def fake_build(*handlers):
        called["build"] += 1
        raise AssertionError("public url should keep the default proxy")

    monkeypatch.setattr(ai_gateway.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(ai_gateway.urllib.request, "build_opener", fake_build)
    status, body, detail = ai_gateway._http_json(
        "https://example.test/v1/models", method="GET", api_key=""
    )
    assert status == 0
    assert body is None
    assert called["urlopen"] == 1
    assert called["build"] == 0
    assert "stop" in detail


def test_manual_default_model_saves_when_models_list_is_empty(tmp_path):
    httpd, token = start_plane(tmp_path)
    try:
        status, created, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={
                "id": "kev",
                "name": "Kev",
                "base_url": "http://192.168.1.120:8022/v1",
                "models": [],
                "default_model": "kev-latest",
                "api_key": "secret-value",
            },
        )
        assert status == 200
        assert created["models"] == ["kev-latest"]
        assert created["default_model"] == "kev-latest"
        assert created["capability"] == "chat"
        assert created["enabled"] is True
        assert "api_key" not in created
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_audio_and_disabled_providers_cannot_enter_chat_proxy(tmp_path):
    mock = start_gateway_mock()
    httpd, token = start_plane(tmp_path)
    try:
        mock_url = f"http://127.0.0.1:{mock.server_address[1]}/v1"
        call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={
                "id": "whisper",
                "base_url": mock_url,
                "models": ["whisper-large-v3"],
                "default_model": "whisper-large-v3",
                "capability": "audio",
                "enabled": True,
                "api_key": "secret-value",
            },
        )
        call(
            httpd,
            "POST",
            "/api/v1/ai/providers",
            token=token,
            payload={
                "id": "old",
                "base_url": mock_url,
                "models": ["demo-model"],
                "default_model": "demo-model",
                "capability": "chat",
                "enabled": False,
                "api_key": "secret-value",
            },
        )
        GatewayMock.hits = []
        status, body, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/chat/completions",
            token=token,
            payload={"provider_id": "whisper", "product_id": "news", "messages": []},
        )
        assert status == 400
        assert "chat" in str(body.get("detail") or "")
        status, body, _headers = call(
            httpd,
            "POST",
            "/api/v1/ai/chat/completions",
            token=token,
            payload={"provider_id": "old", "product_id": "news", "messages": []},
        )
        assert status == 400
        assert "disabled" in str(body.get("detail") or "")
        assert GatewayMock.hits == []
        status, listed, _headers = call(httpd, "GET", "/api/v1/ai/providers", token=token)
        assert status == 200
        by_id = {item["id"]: item for item in listed["items"]}
        assert by_id["whisper"]["capability"] == "audio"
        assert by_id["old"]["enabled"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()
        mock.shutdown()
        mock.server_close()


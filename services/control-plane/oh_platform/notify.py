"""Platform notify channels, idempotent send, audit. Secrets stay write-only."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

from .redact import mask_url
from .store import Store

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_KINDS = {"webhook", "feishu", "wecom"}
MAX_ATTEMPTS = 3
BACKOFF_BASE = 0.05
BACKOFF_CAP = 0.4


class NotifyError(ValueError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def require_http_url(url: str) -> str:
    text = str(url or "").strip()
    parsed = urlparse(text)
    if parsed.scheme not in ALLOWED_SCHEMES or not parsed.netloc:
        raise NotifyError("URL must start with http:// or https://")
    return text


def normalize_notify_secret(raw: object) -> dict:
    if isinstance(raw, dict):
        return {
            "url": str(raw.get("url") or ""),
            "secret": str(raw.get("secret") or ""),
        }
    if isinstance(raw, str) and raw:
        return {"url": "", "secret": raw}
    return {"url": "", "secret": ""}


def channel_secret(secrets: dict, channel_id: str) -> dict:
    return normalize_notify_secret((secrets.get("notify") or {}).get(channel_id))


def stored_url(record: dict, secrets: dict) -> str:
    secret = channel_secret(secrets, record["id"])
    return secret["url"] or str(record.get("url") or "")


def public_channel(record: dict, secrets: dict) -> dict:
    secret = channel_secret(secrets, record["id"])
    url = stored_url(record, secrets)
    masked = record.get("url_masked") or mask_url(url)
    return {
        "id": record["id"],
        "name": record.get("name") or record["id"],
        "kind": record.get("kind") or "webhook",
        "url_masked": masked,
        "has_url": bool(url),
        "has_secret": bool(secret["secret"]),
    }


def _records(store: Store) -> list[dict]:
    rows = store.read_json("notify_channels.json", [])
    return [item for item in rows if isinstance(item, dict) and item.get("id")]


def list_channels(store: Store) -> list[dict]:
    secrets = store.secrets()
    return [public_channel(item, secrets) for item in _records(store)]


def upsert_channel(store: Store, payload: dict, channel_id: str | None = None) -> dict:
    records = _records(store)
    cid = str(channel_id or payload.get("id") or uuid4().hex[:12])
    kind = str(payload.get("kind") or "webhook")
    if kind not in ALLOWED_KINDS:
        raise NotifyError("unsupported channel kind")
    current = next((item for item in records if item["id"] == cid), None)
    secrets = store.secrets()
    existing = channel_secret(secrets, cid)
    incoming_url = str(payload.get("url") or "").strip()
    if incoming_url:
        url = require_http_url(incoming_url)
    elif current:
        url = stored_url(current, secrets)
        if url:
            url = require_http_url(url)
        else:
            raise NotifyError("URL must start with http:// or https://")
    else:
        raise NotifyError("URL must start with http:// or https://")
    record = {
        "id": cid,
        "name": str(payload.get("name") or (current or {}).get("name") or cid),
        "kind": kind,
        "url_masked": mask_url(url),
        "has_url": True,
    }
    records = [item for item in records if item["id"] != cid] + [record]
    store.write_json("notify_channels.json", records)
    next_secret = str(payload["secret"]) if payload.get("secret") else existing["secret"]
    secrets["notify"][cid] = {"url": url, "secret": next_secret}
    store.write_secrets(secrets)
    return public_channel(record, store.secrets())


def delete_channel(store: Store, channel_id: str) -> None:
    records = [item for item in _records(store) if item["id"] != channel_id]
    store.write_json("notify_channels.json", records)
    secrets = store.secrets()
    secrets.get("notify", {}).pop(channel_id, None)
    store.write_secrets(secrets)


def _payload_for(kind: str, text: str) -> dict:
    if kind == "feishu":
        return {"msg_type": "text", "content": {"text": text}}
    if kind == "wecom":
        return {"msgtype": "text", "text": {"content": text}}
    return {"text": text}


def _post(url: str, payload: dict) -> tuple[bool, int, str]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=5) as resp:
            return 200 <= int(resp.status) < 300, int(resp.status), ""
    except urllib.error.HTTPError as exc:
        return False, int(exc.code), str(exc.reason or "")
    except Exception as exc:  # noqa: BLE001
        return False, 0, str(exc)


def _already_sent(store: Store, key: str) -> dict | None:
    for row in store.read_jsonl("notify_audit.jsonl"):
        if row.get("idempotency_key") == key and row.get("ok"):
            return row
    return None


def backoff_delay(attempt: int) -> float:
    return min(BACKOFF_CAP, BACKOFF_BASE * (2 ** (attempt - 1)))


def send_event(store: Store, payload: dict, *, test: bool = False, sleep_fn=None) -> dict:
    channel_id = str(payload.get("channel_id") or "")
    key = str(payload.get("idempotency_key") or "")
    if not channel_id:
        raise NotifyError("channel_id is required")
    if not key:
        raise NotifyError("idempotency_key is required")
    prior = _already_sent(store, key)
    if prior:
        return {**prior, "duplicate": True}
    record = next((item for item in _records(store) if item["id"] == channel_id), None)
    if record is None:
        raise NotifyError("channel not found")
    url = require_http_url(stored_url(record, store.secrets()))
    text = str(payload.get("text") or ("test" if test else ""))
    sleeper = sleep_fn or time.sleep
    ok = False
    status = 0
    detail = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        ok, status, detail = _post(url, _payload_for(record.get("kind") or "webhook", text))
        if ok:
            break
        if attempt < MAX_ATTEMPTS:
            sleeper(backoff_delay(attempt))
    row = {
        "idempotency_key": key,
        "channel_id": channel_id,
        "ok": ok,
        "status": status,
        "detail": detail,
        "test": test,
        "at": utc_now(),
        "duplicate": False,
    }
    store.append_jsonl("notify_audit.jsonl", row)
    return row


def list_audit(store: Store) -> list[dict]:
    return store.read_jsonl("notify_audit.jsonl")

"""AI provider registry, model discovery, probe, and chat proxy. Secrets are write-only."""

from __future__ import annotations

import ipaddress
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse
from uuid import uuid4

from .redact import mask_tail
from .store import Store


ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_CAPABILITIES = {"chat", "audio"}
VERSION_TAIL = re.compile(r"/v\d+[a-z0-9-]*$", re.I)
PASTED_SUFFIXES = ("/chat/completions", "/models")


class GatewayError(ValueError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def require_http_url(url: str) -> str:
    text = str(url or "").strip()
    parsed = urlparse(text)
    if parsed.scheme not in ALLOWED_SCHEMES or not parsed.netloc:
        raise GatewayError("URL must start with http:// or https://")
    return text


def host_bypasses_proxy(url: str) -> bool:
    host = (urlparse(str(url or "")).hostname or "").strip().lower()
    if host == "localhost":
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return bool(address.is_private or address.is_loopback)


def open_url(request: urllib.request.Request, timeout: float):
    target = getattr(request, "full_url", None) or request.get_full_url()
    if host_bypasses_proxy(target):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(request, timeout=timeout)
    return urllib.request.urlopen(request, timeout=timeout)


def join_openai_url(base_url: str, suffix: str) -> str:
    text = require_http_url(base_url).rstrip("/")
    lowered = text.lower()
    for pasted in PASTED_SUFFIXES:
        if lowered.endswith(pasted):
            text = text[: -len(pasted)].rstrip("/")
            lowered = text.lower()
            break
    parsed = urlparse(text)
    path = (parsed.path or "").rstrip("/")
    tail = str(suffix or "").strip().lstrip("/")
    if not tail:
        raise GatewayError("URL suffix is required")
    if VERSION_TAIL.search(path):
        next_path = path + "/" + tail
    else:
        next_path = (path + "/v1/" + tail) if path else "/v1/" + tail
    return urlunparse((parsed.scheme, parsed.netloc, next_path, "", parsed.query, ""))


def redact_detail(detail: str, secret: str = "") -> str:
    text = str(detail or "")
    if secret:
        text = text.replace(secret, mask_tail(secret) or "****")
    text = re.sub(r"(?i)(authorization\s*[:=]\s*)(\S+)", r"\1****", text)
    text = re.sub(r"(?i)bearer\s+\S+", "Bearer ****", text)
    return text


def _as_model_list(value) -> list[str]:
    if isinstance(value, str):
        rows = [part.strip() for part in re.split(r"[\n,]", value) if part.strip()]
    elif isinstance(value, list):
        rows = [str(item).strip() for item in value if str(item).strip()]
    else:
        rows = []
    seen: list[str] = []
    for item in rows:
        if item not in seen:
            seen.append(item)
    return seen


def _capability(record: dict) -> str:
    value = str(record.get("capability") or "chat").strip().lower() or "chat"
    return value if value in ALLOWED_CAPABILITIES else "chat"


def _enabled(record: dict) -> bool:
    if "enabled" not in record:
        return True
    return bool(record.get("enabled"))


def normalize_provider(record: dict) -> dict:
    models = _as_model_list(record.get("models"))
    legacy = str(record.get("model") or "").strip()
    default_model = str(record.get("default_model") or "").strip() or legacy
    if not models and legacy:
        models = [legacy]
    if default_model and default_model not in models:
        models.append(default_model)
    if not default_model and models:
        default_model = models[0]
    return {
        "id": record["id"],
        "name": record.get("name") or record["id"],
        "base_url": record.get("base_url") or "",
        "models": models,
        "default_model": default_model,
        "model": default_model,
        "tier": record.get("tier") or "",
        "capability": _capability(record),
        "enabled": _enabled(record),
    }


def public_provider(record: dict, secrets: dict) -> dict:
    normalized = normalize_provider(record)
    key = str((secrets.get("ai") or {}).get(normalized["id"]) or "")
    return {
        "id": normalized["id"],
        "name": normalized["name"],
        "base_url": normalized["base_url"],
        "models": list(normalized["models"]),
        "default_model": normalized["default_model"],
        "model": normalized["model"],
        "tier": normalized["tier"],
        "capability": normalized["capability"],
        "enabled": normalized["enabled"],
        "has_key": bool(key),
        "key_tail": mask_tail(key),
    }


def list_providers(store: Store) -> list[dict]:
    rows = store.read_json("ai_providers.json", [])
    secrets = store.secrets()
    return [public_provider(item, secrets) for item in rows if isinstance(item, dict) and item.get("id")]


def _load_records(store: Store) -> list[dict]:
    rows = store.read_json("ai_providers.json", [])
    return [item for item in rows if isinstance(item, dict) and item.get("id")]


def _provider_secret(store: Store, provider_id: str) -> str:
    return str((store.secrets().get("ai") or {}).get(provider_id) or "")


def upsert_provider(store: Store, payload: dict, provider_id: str | None = None) -> dict:
    records = _load_records(store)
    pid = str(provider_id or payload.get("id") or uuid4().hex[:12])
    base_url = require_http_url(payload.get("base_url") or "")
    current = next((item for item in records if item["id"] == pid), None)
    merged = dict(current or {})
    merged.update({key: payload[key] for key in payload if key != "api_key"})
    merged["id"] = pid
    merged["name"] = str(payload.get("name") or merged.get("name") or pid)
    merged["base_url"] = base_url
    merged["tier"] = str(payload.get("tier") or merged.get("tier") or "")
    if "capability" in payload:
        capability = str(payload.get("capability") or "chat").strip().lower() or "chat"
        if capability not in ALLOWED_CAPABILITIES:
            raise GatewayError("capability must be chat or audio")
        merged["capability"] = capability
    elif "capability" not in merged:
        merged["capability"] = "chat"
    if "enabled" in payload:
        merged["enabled"] = bool(payload.get("enabled"))
    elif "enabled" not in merged:
        merged["enabled"] = True
    if "models" not in payload and "model" not in payload and "default_model" not in payload and current:
        merged["models"] = current.get("models")
        merged["default_model"] = current.get("default_model")
        merged["model"] = current.get("model")
    record = normalize_provider(merged)
    next_records = []
    replaced = False
    for item in records:
        if item["id"] == pid:
            next_records.append(record)
            replaced = True
        else:
            next_records.append(item)
    if not replaced:
        next_records.append(record)
    store.write_json("ai_providers.json", next_records)
    if "api_key" in payload and payload.get("api_key"):
        secrets = store.secrets()
        secrets["ai"][pid] = str(payload["api_key"])
        store.write_secrets(secrets)
    return public_provider(record, store.secrets())


def delete_provider(store: Store, provider_id: str) -> None:
    records = [item for item in _load_records(store) if item["id"] != provider_id]
    store.write_json("ai_providers.json", records)
    secrets = store.secrets()
    secrets.get("ai", {}).pop(provider_id, None)
    store.write_secrets(secrets)


def _http_json(
    url: str,
    *,
    method: str,
    api_key: str,
    payload: dict | None = None,
    timeout: float = 8,
) -> tuple[int, dict | list | None, str]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    if api_key:
        request.add_header("Authorization", "Bearer " + api_key)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with open_url(request, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = int(resp.status)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
        status = int(exc.code)
        detail = redact_detail(str(exc.reason or "") or raw[:240], api_key)
        parsed = _parse_json(raw)
        return status, parsed, detail
    except Exception as exc:  # noqa: BLE001
        return 0, None, redact_detail(str(exc), api_key)
    return status, _parse_json(raw), ""


def _parse_json(raw: str):
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _model_ids(body) -> list[str]:
    rows = []
    if isinstance(body, dict):
        data = body.get("data")
        if isinstance(data, list):
            rows = data
        elif isinstance(body.get("models"), list):
            rows = body.get("models")
    elif isinstance(body, list):
        rows = body
    found: list[str] = []
    for item in rows:
        if isinstance(item, str):
            name = item.strip()
        elif isinstance(item, dict):
            name = str(item.get("id") or item.get("name") or "").strip()
        else:
            name = ""
        if name and name not in found:
            found.append(name)
    return found


def _usage_tokens(body) -> tuple[int, int, int]:
    usage = body.get("usage") if isinstance(body, dict) else None
    if not isinstance(usage, dict):
        return 0, 0, 0
    prompt_tokens = _int_field(usage, "prompt_tokens")
    completion_tokens = _int_field(usage, "completion_tokens")
    total_tokens = _int_field(usage, "total_tokens") or (prompt_tokens + completion_tokens)
    return prompt_tokens, completion_tokens, total_tokens


def _append_usage(store: Store, row: dict) -> None:
    store.append_jsonl("ai_usage.jsonl", row)


def probe_provider(store: Store, provider_id: str) -> dict:
    record = next((item for item in _load_records(store) if item["id"] == provider_id), None)
    if record is None:
        raise GatewayError("provider not found")
    normalized = normalize_provider(record)
    url = require_http_url(normalized.get("base_url") or "")
    secret = _provider_secret(store, provider_id)
    status = 0
    ok = False
    detail = ""
    try:
        request = urllib.request.Request(url, method="GET")
        with open_url(request, timeout=5) as resp:
            status = int(resp.status)
            ok = 200 <= status < 300
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        ok = False
        detail = redact_detail(str(exc.reason or ""), secret)
    except Exception as exc:  # noqa: BLE001
        detail = redact_detail(str(exc), secret)
    result = {"id": provider_id, "ok": ok, "status": status, "detail": detail, "at": utc_now()}
    _append_usage(
        store,
        {
            "id": provider_id,
            "kind": "probe",
            "ok": ok,
            "status": status,
            "product_id": "unknown",
            "model": normalized.get("default_model") or "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "latency_ms": 0,
            "detail": detail,
            "at": result["at"],
        },
    )
    return result


def discover_models_for_saved(store: Store, provider_id: str, payload: dict | None = None) -> dict:
    del payload  # Saved discovery never accepts a caller-supplied base_url or api_key.
    record = next((item for item in _load_records(store) if item["id"] == provider_id), None)
    if record is None:
        raise GatewayError("provider not found")
    normalized = normalize_provider(record)
    return _discover_models(
        store,
        provider_id=provider_id,
        base_url=normalized.get("base_url") or "",
        api_key=_provider_secret(store, provider_id),
        persist_usage=True,
        model=normalized.get("default_model") or "",
    )


def discover_models_unsaved(store: Store, payload: dict) -> dict:
    base_url = require_http_url(payload.get("base_url") or "")
    api_key = str(payload.get("api_key") or "")
    return _discover_models(
        store,
        provider_id="",
        base_url=base_url,
        api_key=api_key,
        persist_usage=False,
        model="",
    )


def _discover_models(
    store: Store,
    *,
    provider_id: str,
    base_url: str,
    api_key: str,
    persist_usage: bool,
    model: str,
) -> dict:
    url = join_openai_url(base_url, "models")
    started = time.perf_counter()
    status, body, detail = _http_json(url, method="GET", api_key=api_key, timeout=8)
    latency_ms = int((time.perf_counter() - started) * 1000)
    ok = 200 <= status < 300
    models = _model_ids(body) if ok else []
    if not ok and not detail:
        detail = f"HTTP {status}" if status else "request failed"
    detail = redact_detail(detail, api_key)
    result = {
        "ok": ok,
        "status": status,
        "models": models,
        "detail": detail,
        "id": provider_id,
    }
    if persist_usage:
        _append_usage(
            store,
            {
                "id": provider_id,
                "kind": "discover",
                "ok": ok,
                "status": status,
                "product_id": "platform",
                "model": model,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "latency_ms": latency_ms,
                "detail": detail,
                "at": utc_now(),
            },
        )
    return result


def chat_completions(store: Store, payload: dict) -> tuple[int, dict]:
    provider_id = str(payload.get("provider_id") or "").strip()
    if not provider_id:
        raise GatewayError("provider_id is required")
    record = next((item for item in _load_records(store) if item["id"] == provider_id), None)
    if record is None:
        raise GatewayError("provider not found")
    normalized = normalize_provider(record)
    if not normalized.get("enabled", True):
        raise GatewayError("provider is disabled")
    if normalized.get("capability") != "chat":
        raise GatewayError("provider is not a chat model")
    secret = _provider_secret(store, provider_id)
    if not secret:
        raise GatewayError("provider key is not configured")
    model = str(payload.get("model") or normalized.get("default_model") or "").strip()
    if not model:
        raise GatewayError("model is required")
    product_id = str(payload.get("product_id") or "unknown")
    forward = {
        key: value
        for key, value in payload.items()
        if key not in {"provider_id", "product_id", "timeout", "api_key", "base_url"}
    }
    forward["model"] = model
    timeout = payload.get("timeout")
    try:
        timeout_s = float(timeout) if timeout not in (None, "") else 60.0
    except (TypeError, ValueError):
        timeout_s = 60.0
    timeout_s = min(max(timeout_s, 1.0), 180.0)
    url = join_openai_url(normalized.get("base_url") or "", "chat/completions")
    started = time.perf_counter()
    status, body, detail = _http_json(
        url,
        method="POST",
        api_key=secret,
        payload=forward,
        timeout=timeout_s,
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    ok = 200 <= status < 300 and isinstance(body, dict)
    prompt_tokens, completion_tokens, total_tokens = _usage_tokens(body if isinstance(body, dict) else {})
    if not ok and not detail:
        detail = f"HTTP {status}" if status else "request failed"
    detail = redact_detail(detail, secret)
    _append_usage(
        store,
        {
            "id": provider_id,
            "kind": "chat",
            "ok": ok,
            "status": status,
            "product_id": product_id,
            "model": model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "latency_ms": latency_ms,
            "detail": detail,
            "at": utc_now(),
        },
    )
    if ok:
        cleaned = dict(body)
        cleaned.pop("api_key", None)
        return 200, cleaned
    return (status or 502), {"ok": False, "status": status, "detail": detail}


def _int_field(payload: dict, key: str) -> int:
    try:
        return int(payload.get(key) or 0)
    except (TypeError, ValueError):
        return 0


def record_usage(store: Store, payload: dict) -> dict:
    prompt_tokens = _int_field(payload, "prompt_tokens")
    completion_tokens = _int_field(payload, "completion_tokens")
    total_tokens = _int_field(payload, "total_tokens") or (prompt_tokens + completion_tokens)
    row = {
        "id": str(payload.get("id") or ""),
        "kind": str(payload.get("kind") or "usage"),
        "ok": bool(payload.get("ok", True)),
        "status": _int_field(payload, "status"),
        "product_id": str(payload.get("product_id") or "unknown"),
        "model": str(payload.get("model") or ""),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "latency_ms": _int_field(payload, "latency_ms"),
        "at": utc_now(),
    }
    store.append_jsonl("ai_usage.jsonl", row)
    return row


def list_usage(store: Store) -> dict:
    items = store.read_jsonl("ai_usage.jsonl")
    summary = {"requests": 0, "ok": 0, "total_tokens": 0}
    by_product: dict[str, dict] = {}
    for item in items:
        product_id = str(item.get("product_id") or "unknown")
        tokens = _int_field(item, "total_tokens")
        ok = bool(item.get("ok"))
        summary["requests"] += 1
        summary["ok"] += 1 if ok else 0
        summary["total_tokens"] += tokens
        bucket = by_product.setdefault(product_id, {"requests": 0, "ok": 0, "total_tokens": 0})
        bucket["requests"] += 1
        bucket["ok"] += 1 if ok else 0
        bucket["total_tokens"] += tokens
    return {"items": items, "summary": summary, "by_product": by_product}

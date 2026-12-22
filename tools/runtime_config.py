"""Read-only helper for .oharness/runtime.json. Does not start services."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


def platform_root() -> Path:
    return Path(__file__).resolve().parents[1]


def runtime_path(root: Path | None = None) -> Path:
    return (platform_root() if root is None else root) / ".oharness" / "runtime.json"


def schema() -> dict:
    path = platform_root() / "packages" / "contract" / "runtime.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_runtime(root: Path | None = None) -> dict | None:
    path = runtime_path(root)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def validate_runtime(payload: object) -> list[str]:
    validator = Draft202012Validator(schema())
    return [exc.message for exc in validator.iter_errors(payload)]


def product_record(product_id: str, root: Path | None = None) -> dict | None:
    payload = load_runtime(root)
    if not payload:
        return None
    errors = validate_runtime(payload)
    if errors:
        raise ValidationError("; ".join(errors))
    record = (payload.get("products") or {}).get(product_id)
    return record if isinstance(record, dict) else None


def product_port(product_id: str, root: Path | None = None) -> int | None:
    record = product_record(product_id, root)
    if not record:
        return None
    port = record.get("port")
    return port if isinstance(port, int) else None


def product_admin_port(product_id: str, root: Path | None = None) -> int | None:
    record = product_record(product_id, root)
    if not record:
        return None
    port = record.get("admin_port")
    if isinstance(port, int):
        return port
    fallback = record.get("port")
    return fallback if isinstance(fallback, int) else None


def runtime_js_path(root: Path | None = None) -> Path:
    return (platform_root() if root is None else root) / ".oharness" / "runtime.js"


def runtime_js_payload(root: Path | None = None) -> dict[str, dict]:
    payload = load_runtime(root)
    if not payload:
        return {}
    errors = validate_runtime(payload)
    if errors:
        raise ValidationError("; ".join(errors))
    mapped: dict[str, dict] = {}
    for product_id, record in (payload.get("products") or {}).items():
        if not isinstance(record, dict):
            continue
        item: dict[str, int] = {}
        if isinstance(record.get("port"), int):
            item["port"] = record["port"]
        if isinstance(record.get("admin_port"), int):
            item["admin_port"] = record["admin_port"]
        if item:
            mapped[str(product_id)] = item
    platform = payload.get("platform")
    if isinstance(platform, dict) and isinstance(platform.get("admin_port"), int):
        mapped["platform"] = {"admin_port": platform["admin_port"]}
    return mapped


def existing_runtime_js(root: Path) -> dict:
    path = runtime_js_path(root)
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8").strip()
    prefix = "window.__OH_RUNTIME__ = "
    if not text.startswith(prefix):
        return {}
    raw = text[len(prefix) :].rstrip().rstrip(";")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def platform_token(root: Path, data_dir: Path | None = None) -> str:
    folder = Path(data_dir) if data_dir is not None else root / ".oharness" / "platform"
    token_path = folder / "session.token"
    if token_path.is_file():
        token = token_path.read_text(encoding="utf-8").strip()
        if token:
            return token
    existing = existing_runtime_js(root).get("platform")
    if isinstance(existing, dict) and isinstance(existing.get("token"), str):
        return existing["token"]
    return ""


def write_runtime_js(root: Path | None = None, data_dir: Path | None = None) -> Path | None:
    base = platform_root() if root is None else root
    mapped = runtime_js_payload(base)
    if not mapped:
        return None
    token = platform_token(base, data_dir)
    platform = mapped.get("platform")
    if isinstance(platform, dict) and token:
        platform["token"] = token
    path = runtime_js_path(base)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "window.__OH_RUNTIME__ = " + json.dumps(mapped, ensure_ascii=False, separators=(",", ":")) + ";\n"
    path.write_text(body, encoding="utf-8")
    return path

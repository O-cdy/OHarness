"""Local bearer token. Never log or echo the token."""

from __future__ import annotations

import secrets
from pathlib import Path


def load_or_create_token(path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        token = path.read_text(encoding="utf-8").strip()
        if token:
            return token
    token = secrets.token_urlsafe(32)
    path.write_text(token + "\n", encoding="utf-8")
    return token


def bearer_token(header: str | None) -> str:
    if not header:
        return ""
    prefix = "Bearer "
    if header.startswith(prefix):
        return header[len(prefix) :].strip()
    return ""


def token_matches(expected: str, given: str) -> bool:
    if not expected or not given:
        return False
    return secrets.compare_digest(expected, given)

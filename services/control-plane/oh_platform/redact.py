"""Shared write-only secret masking."""

from __future__ import annotations

from urllib.parse import urlparse


def mask_tail(secret: str) -> str:
    if not secret:
        return ""
    if len(secret) <= 4:
        return "****"
    return "****" + secret[-4:]


def mask_url(url: str) -> str:
    text = str(url or "").strip()
    if not text:
        return ""
    parsed = urlparse(text)
    if parsed.scheme and parsed.netloc:
        rest = (parsed.path or "") + (("?" + parsed.query) if parsed.query else "")
        if rest and rest != "/":
            return f"{parsed.scheme}://{parsed.netloc}/{mask_tail(rest.lstrip('/'))}"
        return f"{parsed.scheme}://{parsed.netloc}"
    return mask_tail(text)

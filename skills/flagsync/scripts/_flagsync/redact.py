"""Redact secrets from CLI output and plan artifacts."""

from __future__ import annotations

import re
from typing import Any

_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|master[_-]?key|password|authorization)\s*[:=]\s*\S+"),
    re.compile(r"Authorization:\s*\S+", re.I),
    re.compile(r"FLAGSMITH_[A-Z0-9_]+=\S+"),
]

_KEY_HINTS = frozenset(
    {
        "api_key",
        "apikey",
        "token",
        "master_api_key",
        "environment_key",
        "authorization",
        "password",
        "secret",
    }
)


def redact_text(text: str) -> str:
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub(lambda m: m.group(0).split("=")[0] + "=<redacted>", out)
    return out


def redact_obj(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _redact_value(k, v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_obj(v) for v in obj]
    return obj


def _redact_value(key: str, value: Any) -> Any:
    if key == "_keys" and isinstance(value, dict):
        return {k: "<redacted>" for k in value}
    lk = key.lower().replace("-", "_")
    if lk in ("source", "destination") and isinstance(value, str) and len(value) >= 8:
        return "<redacted>"
    if any(h in lk for h in _KEY_HINTS):
        return "<redacted>"
    return redact_obj(value)
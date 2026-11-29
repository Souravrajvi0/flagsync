"""Normalize Flagsmith flag list entries for deterministic comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .fingerprint import canonical_json, fingerprint_env


@dataclass(frozen=True)
class NormalizedFlag:
    name: str
    enabled: bool
    value: Any
    value_type: str
    feature_type: str
    segment_override_count: int
    identity_override_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "enabled": self.enabled,
            "value": self.value,
            "value_type": self.value_type,
            "feature_type": self.feature_type,
            "segment_override_count": self.segment_override_count,
            "identity_override_count": self.identity_override_count,
        }


def coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("true", "1", "yes", "on"):
            return True
        if lowered in ("false", "0", "no", "off", ""):
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    raise ValueError(f"Cannot coerce {value!r} to boolean")


def infer_value_type(value: Any, declared: str | None = None) -> str:
    if declared and declared not in ("standard", ""):
        return declared
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    return "json"


def normalize_flag(raw: dict[str, Any]) -> NormalizedFlag:
    name = str(raw.get("feature") or raw.get("name") or "").strip()
    if not name:
        raise ValueError(f"Flag missing name: {raw!r}")
    enabled = coerce_bool(raw.get("enabled"))
    value = raw.get("value")
    # Preserve distinction: null vs false vs 0 vs ""
    feature_type = str(raw.get("type") or "standard")
    value_type = infer_value_type(value, str(raw.get("value_type") or feature_type))
    seg = int(raw.get("segment_overrides") or 0)
    ident = int(raw.get("identity_overrides") or 0)
    return NormalizedFlag(
        name=name,
        enabled=enabled,
        value=value,
        value_type=value_type,
        feature_type=feature_type,
        segment_override_count=seg,
        identity_override_count=ident,
    )


def normalize_environment(raw_flags: Iterable[dict[str, Any]]) -> dict[str, NormalizedFlag]:
    out: dict[str, NormalizedFlag] = {}
    for item in raw_flags:
        flag = normalize_flag(item)
        out[flag.name] = flag
    return out


def env_snapshot_dict(flags: dict[str, NormalizedFlag]) -> dict[str, dict[str, Any]]:
    return {k: v.to_dict() for k, v in sorted(flags.items())}


def env_fingerprint(flags: dict[str, NormalizedFlag]) -> str:
    return fingerprint_env(env_snapshot_dict(flags))


def equivalent_value(a: Any, b: Any) -> bool:
    """Strict serialized equality for plan verification."""
    return canonical_json(a) == canonical_json(b)
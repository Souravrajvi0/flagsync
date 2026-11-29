"""Full environment state: defaults + targeting fingerprints."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cli import CLIContext
from .discovery import discover_environment, fetch_flags
from .fingerprint import sha256_hex, canonical_json
from .normalize import NormalizedFlag, env_fingerprint, env_snapshot_dict
from .targeting import discover_feature_targeting, targeting_map_fingerprint


@dataclass
class EnvironmentState:
    flags: dict[str, NormalizedFlag]
    targeting: dict[str, list[Any]]
    defaults_fingerprint: str
    targeting_fingerprint: str
    combined_fingerprint: str


def combined_fingerprint(defaults_fp: str, targeting_fp: str) -> str:
    return sha256_hex(canonical_json({"defaults": defaults_fp, "targeting": targeting_fp}))


def _targeting_candidates(
    raw: list[dict[str, Any]], feature_scope: set[str] | None
) -> list[str]:
    names: set[str] = set()
    for row in raw:
        name = str(row.get("feature") or "")
        if not name:
            continue
        seg = int(row.get("segment_overrides") or 0)
        ident = int(row.get("identity_overrides") or 0)
        if feature_scope is not None and name in feature_scope:
            names.add(name)
        elif seg > 0 or ident > 0:
            names.add(name)
    if feature_scope:
        names |= feature_scope
    return sorted(names)


def discover_full_state(
    ctx: CLIContext,
    environment_key: str,
    feature_scope: set[str] | None = None,
) -> EnvironmentState:
    flags = discover_environment(ctx, environment_key)
    raw = fetch_flags(ctx, environment_key)
    candidates = _targeting_candidates(raw, feature_scope)
    targeting: dict[str, list[Any]] = {}
    for name in candidates:
        targeting[name] = discover_feature_targeting(ctx, environment_key, name)
    defaults_fp = env_fingerprint(flags)
    tgt_fp = targeting_map_fingerprint(targeting)
    return EnvironmentState(
        flags=flags,
        targeting=targeting,
        defaults_fingerprint=defaults_fp,
        targeting_fingerprint=tgt_fp,
        combined_fingerprint=combined_fingerprint(defaults_fp, tgt_fp),
    )


def env_snapshot_dict_with_targeting(state: EnvironmentState) -> dict[str, Any]:
    return {
        "defaults": env_snapshot_dict(state.flags),
        "targeting": {
            k: [o.to_dict() for o in v] for k, v in sorted(state.targeting.items()) if v
        },
    }
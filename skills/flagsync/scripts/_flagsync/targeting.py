"""Segment and identity override discovery, normalization, and comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cli import CLIContext, run_json
from .fingerprint import canonical_json, sha256_hex
from .normalize import coerce_bool, equivalent_value, infer_value_type


@dataclass(frozen=True)
class NormalizedOverride:
    kind: str  # segment | identity
    feature: str
    segment_name: str | None
    segment_id: int | None
    identifier: str | None
    priority: int
    enabled: bool
    value: Any
    value_type: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "feature": self.feature,
            "segment_name": self.segment_name,
            "segment_id": self.segment_id,
            "identifier": self.identifier,
            "priority": self.priority,
            "enabled": self.enabled,
            "value": self.value,
            "value_type": self.value_type,
        }


def _ctx_env(ctx: CLIContext, environment_key: str) -> CLIContext:
    return CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=environment_key,
        config_path=ctx.config_path,
    )


def fetch_segment_overrides(ctx: CLIContext, environment_key: str, feature: str) -> list[dict[str, Any]]:
    data = run_json(["flag", "list", "--feature", feature], ctx=_ctx_env(ctx, environment_key))
    if not data:
        return []
    return data if isinstance(data, list) else [data]


def fetch_identity_overrides(ctx: CLIContext, environment_key: str, feature: str) -> list[dict[str, Any]]:
    data = run_json(
        ["flag", "list", "--feature", feature, "--identities"],
        ctx=_ctx_env(ctx, environment_key),
    )
    if not data:
        return []
    return data if isinstance(data, list) else [data]


def normalize_segment_override(feature: str, raw: dict[str, Any]) -> NormalizedOverride:
    seg = raw.get("segment") or {}
    enabled = coerce_bool(raw.get("enabled"))
    value = raw.get("value")
    return NormalizedOverride(
        kind="segment",
        feature=feature,
        segment_name=str(seg.get("name") or ""),
        segment_id=int(seg["id"]) if seg.get("id") is not None else None,
        identifier=None,
        priority=int(raw.get("priority") or 0),
        enabled=enabled,
        value=value,
        value_type=infer_value_type(value, str(raw.get("type") or "standard")),
    )


def normalize_identity_override(feature: str, raw: dict[str, Any]) -> NormalizedOverride:
    enabled = coerce_bool(raw.get("enabled"))
    value = raw.get("value")
    ident = raw.get("identifier") or raw.get("identity") or raw.get("identity_identifier")
    return NormalizedOverride(
        kind="identity",
        feature=feature,
        segment_name=None,
        segment_id=None,
        identifier=str(ident) if ident is not None else None,
        priority=int(raw.get("priority") or 0),
        enabled=enabled,
        value=value,
        value_type=infer_value_type(value, str(raw.get("type") or "standard")),
    )


def discover_feature_targeting(
    ctx: CLIContext, environment_key: str, feature: str
) -> list[NormalizedOverride]:
    out: list[NormalizedOverride] = []
    for raw in fetch_segment_overrides(ctx, environment_key, feature):
        try:
            out.append(normalize_segment_override(feature, raw))
        except (ValueError, TypeError):
            continue
    try:
        for raw in fetch_identity_overrides(ctx, environment_key, feature):
            out.append(normalize_identity_override(feature, raw))
    except Exception:
        pass
    return sorted(out, key=lambda o: (o.kind, o.segment_name or "", o.identifier or "", o.priority))


def discover_environment_targeting(
    ctx: CLIContext, environment_key: str, features: list[str]
) -> dict[str, list[NormalizedOverride]]:
    result: dict[str, list[NormalizedOverride]] = {}
    for name in sorted(features):
        result[name] = discover_feature_targeting(ctx, environment_key, name)
    return result


def targeting_fingerprint(overrides: list[NormalizedOverride]) -> str:
    semantic = []
    for o in overrides:
        semantic.append(
            {
                "kind": o.kind,
                "segment_name": o.segment_name,
                "identifier": o.identifier,
                "priority": o.priority,
                "enabled": o.enabled,
                "value": o.value,
                "value_type": o.value_type,
            }
        )
    return sha256_hex(canonical_json(semantic))


def targeting_map_fingerprint(targeting: dict[str, list[NormalizedOverride]]) -> str:
    payload = {k: targeting_fingerprint(v) for k, v in sorted(targeting.items())}
    return sha256_hex(canonical_json(payload))


def compare_targeting(
    feature: str,
    source: list[NormalizedOverride],
    dest: list[NormalizedOverride],
) -> list[dict[str, Any]]:
    """Return structured targeting diffs for one feature."""
    diffs: list[dict[str, Any]] = []
    src_by_seg = {o.segment_name: o for o in source if o.kind == "segment" and o.segment_name}
    dst_by_seg = {o.segment_name: o for o in dest if o.kind == "segment" and o.segment_name}
    src_ids = {o.identifier: o for o in source if o.kind == "identity" and o.identifier}
    dst_ids = {o.identifier: o for o in dest if o.kind == "identity" and o.identifier}

    for name, o in src_by_seg.items():
        d = dst_by_seg.get(name)
        if not d:
            diffs.append(
                {
                    "feature": feature,
                    "kind": "segment_override_missing_on_destination",
                    "segment": name,
                    "source": o.to_dict(),
                    "destination": None,
                }
            )
        elif o.enabled != d.enabled or not equivalent_value(o.value, d.value) or o.priority != d.priority:
            diffs.append(
                {
                    "feature": feature,
                    "kind": "segment_override_diff",
                    "segment": name,
                    "source": o.to_dict(),
                    "destination": d.to_dict(),
                }
            )

    for name, d in dst_by_seg.items():
        if name not in src_by_seg:
            diffs.append(
                {
                    "feature": feature,
                    "kind": "segment_override_dest_only",
                    "segment": name,
                    "source": None,
                    "destination": d.to_dict(),
                }
            )

    for ident, o in src_ids.items():
        d = dst_ids.get(ident)
        if not d:
            diffs.append(
                {
                    "feature": feature,
                    "kind": "identity_override_missing_on_destination",
                    "identifier": ident,
                    "source": o.to_dict(),
                    "destination": None,
                }
            )
        elif o.enabled != d.enabled or not equivalent_value(o.value, d.value):
            diffs.append(
                {
                    "feature": feature,
                    "kind": "identity_override_diff",
                    "identifier": ident,
                    "source": o.to_dict(),
                    "destination": d.to_dict(),
                }
            )
    return diffs


def segment_rules_fingerprint(ctx: CLIContext, segment_name: str) -> str | None:
    try:
        seg = run_json(["segment", "get", segment_name], ctx=ctx)
    except Exception:
        return None
    if not seg:
        return None
    rules = seg.get("rules")
    name = seg.get("name")
    return sha256_hex(canonical_json({"name": name, "rules": rules}))


def parse_sync_segment_specs(specs: list[str]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for spec in specs:
        if ":" not in spec:
            raise ValueError(f"Invalid --sync-segment {spec!r}; expected feature:segment_name")
        feat, seg = spec.split(":", 1)
        out.append((feat.strip(), seg.strip()))
    return out


def segment_override_cli_ops(source: NormalizedOverride) -> list[dict[str, Any]]:
    if source.kind != "segment" or not source.segment_name:
        raise ValueError("Only segment overrides are writable via CLI in this release")
    args = ["flag", "update", source.feature, "--segment", source.segment_name]
    if source.enabled:
        args.append("--enable")
    else:
        args.append("--disable")
    if source.value is not None:
        args += ["--value", str(source.value)]
        if source.value_type in ("integer", "string", "boolean"):
            args += ["--type", source.value_type]
    if source.priority:
        args += ["--priority", str(source.priority)]
    return [
        {
            "op": "segment_override_sync",
            "feature": source.feature,
            "segment": source.segment_name,
            "cli": args,
        }
    ]
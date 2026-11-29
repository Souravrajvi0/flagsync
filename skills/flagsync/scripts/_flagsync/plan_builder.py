"""Build immutable promotion plans."""

from __future__ import annotations

import uuid
from typing import Any

from .capabilities import CAPABILITIES
from .compare import DiffKind, FlagDiff
from .fingerprint import plan_fingerprint
from .normalize import NormalizedFlag, env_fingerprint, env_snapshot_dict
from .store import utc_now_iso


def _operations_for_feature(
    feature: str,
    kinds: set[DiffKind],
    source: NormalizedFlag,
    dest: NormalizedFlag,
) -> list[dict[str, Any]]:
    ops: list[dict[str, Any]] = []
    if DiffKind.ENABLED_STATE in kinds:
        if source.enabled:
            ops.append(
                {
                    "op": "flag_enable",
                    "feature": feature,
                    "cli": ["flag", "update", feature, "--enable"],
                }
            )
        else:
            ops.append(
                {
                    "op": "flag_disable",
                    "feature": feature,
                    "cli": ["flag", "update", feature, "--disable"],
                }
            )
    if DiffKind.REMOTE_VALUE in kinds and source.value is not None:
        vtype = source.value_type if source.value_type not in ("standard", "null") else None
        args = ["flag", "update", feature, "--value", str(source.value)]
        if vtype in ("integer", "string", "boolean"):
            args += ["--type", vtype]
        ops.append({"op": "flag_set_value", "feature": feature, "cli": args})
    return ops


def build_plan(
    *,
    instance: str,
    project_id: int,
    project_name: str,
    source_env: str,
    source_key: str,
    dest_env: str,
    dest_key: str,
    source_flags: dict[str, NormalizedFlag],
    dest_flags: dict[str, NormalizedFlag],
    diffs: list[FlagDiff],
    selected_features: set[str],
    exclude: set[str],
) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    preserved: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []
    skipped: list[str] = []
    by_feature: dict[str, list[FlagDiff]] = {}
    for diff in diffs:
        by_feature.setdefault(diff.feature, []).append(diff)

    for feature, fdiffs in sorted(by_feature.items()):
        if feature in exclude:
            skipped.append(feature)
            continue
        if selected_features and feature not in selected_features:
            continue
        s = source_flags.get(feature)
        d = dest_flags.get(feature)
        if not s or not d:
            unsupported.append(
                {
                    "feature": feature,
                    "reason": fdiffs[0].kind.value,
                    "detail": fdiffs[0].detail,
                }
            )
            continue
        kinds = {d.kind for d in fdiffs}
        if DiffKind.TARGETING in kinds:
            preserved.append(
                {
                    "feature": feature,
                    "reason": "segment/identity overrides preserved by default",
                    "destination_overrides": d.segment_override_count,
                    "source_overrides": s.segment_override_count,
                    "warning": "Effective behaviour may differ despite matching defaults",
                }
            )
        if DiffKind.VARIANT in kinds:
            unsupported.append(
                {
                    "feature": feature,
                    "reason": "multivariate / unsupported type",
                    "detail": next(d.detail for d in fdiffs if d.kind == DiffKind.VARIANT),
                }
            )
        mutable = kinds - {DiffKind.TARGETING, DiffKind.VARIANT, DiffKind.MISSING_IN_SOURCE, DiffKind.MISSING_IN_DESTINATION, DiffKind.UNSUPPORTED}
        if not mutable:
            continue
        ops = _operations_for_feature(feature, mutable, s, d)
        if ops:
            entries.append(
                {
                    "feature": feature,
                    "before": d.to_dict(),
                    "after": s.to_dict(),
                    "operations": ops,
                }
            )
    dest_fp = env_fingerprint(dest_flags)
    plan: dict[str, Any] = {
        "plan_id": str(uuid.uuid4()),
        "created_at": utc_now_iso(),
        "instance": instance,
        "project_id": project_id,
        "project_name": project_name,
        "source_environment": source_env,
        "source_environment_key": "<redacted>",
        "destination_environment": dest_env,
        "destination_environment_key": "<redacted>",
        "selected_features": sorted(selected_features) if selected_features else "all_diffs",
        "excluded_features": sorted(exclude),
        "operations_bundle": entries,
        "preserved": preserved,
        "unsupported": unsupported,
        "skipped": sorted(skipped),
        "risk_warnings": _risk_warnings(dest_env, preserved, unsupported),
        "destination_fingerprint_at_plan": dest_fp,
        "destination_snapshot_at_plan": env_snapshot_dict(dest_flags),
        "rollback_snapshot": env_snapshot_dict(
            {k: dest_flags[k] for k in {e["feature"] for e in entries} if k in dest_flags}
        ),
        "cli_capabilities": {k: v["support"] for k, v in CAPABILITIES.items()},
        "dry_run_only_until_approved": True,
    }
    plan["plan_fingerprint"] = plan_fingerprint(plan)
    plan["_keys"] = {"source": source_key, "destination": dest_key}
    return plan


def _risk_warnings(dest_env: str, preserved: list[Any], unsupported: list[Any]) -> list[str]:
    warnings: list[str] = []
    from .env_resolve import is_productionish

    if is_productionish(dest_env):
        warnings.append("Destination looks like production; requires explicit production approval")
    if preserved:
        warnings.append(
            f"{len(preserved)} feature(s) have targeting differences that will remain on destination"
        )
    if unsupported:
        warnings.append(f"{len(unsupported)} unsupported difference(s) will not be auto-applied")
    warnings.append("FlagSync is not atomic; partial failures are possible")
    return warnings
"""Build immutable promotion plans."""

from __future__ import annotations

import uuid
from typing import Any

from .capabilities import CAPABILITIES
from .compare import DiffKind, FlagDiff
from .fingerprint import plan_fingerprint
from .normalize import NormalizedFlag, env_fingerprint, env_snapshot_dict
from .env_state import combined_fingerprint
from .store import utc_now_iso
from .targeting import (
    NormalizedOverride,
    segment_override_cli_ops,
    segment_rules_fingerprint,
    targeting_fingerprint,
    targeting_map_fingerprint,
)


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
    source_targeting: dict[str, list[NormalizedOverride]],
    dest_targeting: dict[str, list[NormalizedOverride]],
    targeting_diffs: list[dict[str, Any]],
    sync_segments: list[tuple[str, str]],
    ctx: Any,
) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    segment_entries: list[dict[str, Any]] = []
    preserved: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []
    skipped: list[str] = []
    by_feature: dict[str, list[FlagDiff]] = {}
    for diff in diffs:
        by_feature.setdefault(diff.feature, []).append(diff)

    sync_set = {(f, s) for f, s in sync_segments}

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
                {"feature": feature, "reason": fdiffs[0].kind.value, "detail": fdiffs[0].detail}
            )
            continue
        kinds = {x.kind for x in fdiffs}
        feat_tdiffs = [t for t in targeting_diffs if t.get("feature") == feature]
        if DiffKind.TARGETING in kinds or feat_tdiffs:
            preserved.append(
                {
                    "feature": feature,
                    "reason": "targeting preserved unless --sync-segment requested",
                    "source_targeting_fp": targeting_fingerprint(source_targeting.get(feature, [])),
                    "dest_targeting_fp": targeting_fingerprint(dest_targeting.get(feature, [])),
                    "targeting_diffs": feat_tdiffs,
                    "warning": "Effective evaluation may differ despite matching defaults",
                }
            )
        if DiffKind.VARIANT in kinds:
            unsupported.append(
                {
                    "feature": feature,
                    "reason": "multivariate / unsupported type",
                    "detail": next(x.detail for x in fdiffs if x.kind == DiffKind.VARIANT),
                }
            )
        mutable = kinds - {
            DiffKind.TARGETING,
            DiffKind.VARIANT,
            DiffKind.MISSING_IN_SOURCE,
            DiffKind.MISSING_IN_DESTINATION,
            DiffKind.UNSUPPORTED,
        }
        if DiffKind.REMOTE_VALUE in kinds and s.value is None and d.value is not None:
            unsupported.append(
                {
                    "feature": feature,
                    "reason": "promote_clear_remote_value",
                    "detail": "Promoting an empty/null source remote value is not supported via CLI; clear manually or use API",
                }
            )
            mutable = mutable - {DiffKind.REMOTE_VALUE}
        if mutable:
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

    for feat, seg_name in sync_set:
        src_overrides = source_targeting.get(feat, [])
        src = next((o for o in src_overrides if o.segment_name == seg_name), None)
        if not src:
            unsupported.append(
                {
                    "feature": feat,
                    "segment": seg_name,
                    "reason": "source_override_missing",
                }
            )
            continue
        rules_fp = segment_rules_fingerprint(ctx, seg_name)
        dst_match = next((o for o in dest_targeting.get(feat, []) if o.segment_name == seg_name), None)
        before_dict = dst_match.to_dict() if dst_match else None
        after_dict = src.to_dict()
        before_o = (
            NormalizedOverride(
                kind=before_dict["kind"],
                feature=feat,
                segment_name=before_dict.get("segment_name"),
                segment_id=before_dict.get("segment_id"),
                identifier=before_dict.get("identifier"),
                priority=int(before_dict.get("priority") or 0),
                enabled=bool(before_dict.get("enabled")),
                value=before_dict.get("value"),
                value_type=str(before_dict.get("value_type") or "null"),
            )
            if before_dict
            else None
        )
        if before_o and targeting_fingerprint([before_o]) == targeting_fingerprint([src]):
            skipped.append(f"{feat}:segment:{seg_name}")
            continue
        segment_entries.append(
            {
                "feature": feat,
                "segment": seg_name,
                "segment_rules_fingerprint": rules_fp,
                "before": before_dict,
                "after": after_dict,
                "operations": segment_override_cli_ops(src),
                "note": "Environment-level override only; project segment rules are not modified",
            }
        )

    dest_fp = env_fingerprint(dest_flags)
    dest_tgt_fp = targeting_map_fingerprint(dest_targeting)
    combined = combined_fingerprint(dest_fp, dest_tgt_fp)

    dest_targeting_snapshot = {
        k: [o.to_dict() for o in v] for k, v in sorted(dest_targeting.items()) if v
    }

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
        "sync_segments_requested": [f"{a}:{b}" for a, b in sync_segments],
        "operations_bundle": entries,
        "segment_operations_bundle": segment_entries,
        "targeting_diffs": targeting_diffs,
        "preserved": preserved,
        "unsupported": unsupported,
        "skipped": sorted(skipped),
        "risk_warnings": _risk_warnings(dest_env, preserved, unsupported, segment_entries),
        "destination_fingerprint_at_plan": dest_fp,
        "destination_targeting_fingerprint_at_plan": dest_tgt_fp,
        "destination_combined_fingerprint_at_plan": combined,
        "destination_snapshot_at_plan": env_snapshot_dict(dest_flags),
        "destination_targeting_snapshot_at_plan": dest_targeting_snapshot,
        "rollback_snapshot": env_snapshot_dict(
            {k: dest_flags[k] for k in {e["feature"] for e in entries} if k in dest_flags}
        ),
        "rollback_targeting_snapshot": {
            k: [o.to_dict() for o in dest_targeting[k]]
            for k in {e["feature"] for e in entries} | {e["feature"] for e in segment_entries}
            if k in dest_targeting
        },
        "cli_capabilities": {k: v["support"] for k, v in CAPABILITIES.items()},
        "dry_run_only_until_approved": True,
    }
    plan["plan_fingerprint"] = plan_fingerprint(plan)
    plan["_keys"] = {"source": source_key, "destination": dest_key}
    return plan


def _risk_warnings(
    dest_env: str, preserved: list[Any], unsupported: list[Any], segment_ops: list[Any]
) -> list[str]:
    warnings: list[str] = []
    from .env_resolve import is_productionish

    if is_productionish(dest_env):
        warnings.append("Destination looks like production; requires explicit production approval")
    if preserved:
        warnings.append(f"{len(preserved)} feature(s) have targeting differences noted in plan")
    if segment_ops:
        warnings.append(f"{len(segment_ops)} segment override(s) will be synchronized at environment level")
    if unsupported:
        warnings.append(f"{len(unsupported)} unsupported difference(s) will not be auto-applied")
    warnings.append("FlagSync is not atomic; partial failures are possible")
    warnings.append("approval-token approved is a local gate — obtain explicit human consent first")
    return warnings
"""Rollback with segment override support and post-apply verification."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cli import CLIContext, run_flagsmith
from .env_state import discover_full_state
from .normalize import NormalizedFlag, equivalent_value, normalize_flag
from .targeting import (
    NormalizedOverride,
    discover_feature_targeting,
    segment_override_cli_ops,
    targeting_fingerprint,
)


@dataclass
class RollbackResult:
    ok: bool
    complete: bool
    restored_defaults: list[str]
    restored_segments: list[dict[str, str]]
    failures: list[dict[str, Any]]
    conflicts: list[dict[str, Any]]
    verification_mismatches: list[dict[str, Any]]


def _norm_override_from_dict(feature: str, data: dict[str, Any] | None) -> NormalizedOverride | None:
    if not data:
        return None
    return NormalizedOverride(
        kind=data.get("kind") or "segment",
        feature=feature,
        segment_name=data.get("segment_name"),
        segment_id=data.get("segment_id"),
        identifier=data.get("identifier"),
        priority=int(data.get("priority") or 0),
        enabled=bool(data.get("enabled")),
        value=data.get("value"),
        value_type=str(data.get("value_type") or "null"),
    )


def rollback_operations_for_plan(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministic restore ops from plan snapshots (filtered by apply journal when present)."""
    journal = plan.get("apply_journal")
    journal_applied = (journal or {}).get("applied", []) if journal is not None else []
    use_journal = journal is not None

    def _applied(feat: str, ops: tuple[str, ...], segment: str | None = None) -> bool:
        if not use_journal:
            return True
        for e in journal_applied:
            if e.get("feature") != feat:
                continue
            if segment and e.get("segment") == segment and e.get("op") in ops:
                return True
            if not segment and e.get("op") in ops:
                return True
        return False
    ops: list[dict[str, Any]] = []

    for bundle in plan.get("operations_bundle", []):
        feat = bundle.get("feature")
        before = bundle.get("before", {})
        if not _applied(feat, ("flag_enable", "flag_disable", "flag_set_value")):
            continue
        enabled = bool(before.get("enabled"))
        ops.append(
            {
                "kind": "default",
                "feature": feat,
                "op": "default_restore",
                "cli": ["flag", "update", feat, "--enable" if enabled else "--disable"],
            }
        )
        after = bundle.get("after", {})
        value_changed = not equivalent_value(before.get("value"), after.get("value"))
        value_applied = _applied(feat, ("flag_set_value",)) or (not use_journal and value_changed)
        if not value_applied or not value_changed:
            continue
        val = before.get("value")
        vtype = before.get("value_type") or "null"
        if val is not None and val != "":
            cli = ["flag", "update", feat, "--value", str(val)]
            if vtype in ("integer", "string", "boolean"):
                cli += ["--type", vtype]
            ops.append({"kind": "default", "feature": feat, "op": "default_value_restore", "cli": cli})
        elif vtype in ("integer", "boolean"):
            ops.append(
                {
                    "kind": "default",
                    "feature": feat,
                    "op": "default_value_clear_unsupported",
                    "unsupported": True,
                    "reason": "typed_remote_value_clear_requires_flagsmith_api",
                    "cli": [],
                }
            )
        else:
            ops.append(
                {
                    "kind": "default",
                    "feature": feat,
                    "op": "default_value_clear",
                    "cli": ["flag", "update", feat, "--value", ""],
                    "note": "Attempts CLI clear of string/empty remote value; verify after rollback",
                }
            )

    for bundle in plan.get("segment_operations_bundle", []):
        feat = bundle.get("feature")
        seg = bundle.get("segment")
        if not _applied(feat, ("segment_override_sync",), segment=seg):
            continue
        before = bundle.get("before")
        if before is None:
            ops.append(
                {
                    "kind": "segment",
                    "feature": feat,
                    "segment": seg,
                    "op": "segment_override_delete",
                    "cli": ["flag", "delete", feat, "--segment", seg],
                }
            )
        else:
            o = _norm_override_from_dict(feat, before)
            if o:
                for sop in segment_override_cli_ops(o):
                    sop["segment"] = seg
                    ops.append({"kind": "segment", **sop})
    return ops


def detect_rollback_conflicts(
    plan: dict[str, Any],
    ctx: CLIContext,
    dest_key: str,
) -> list[dict[str, Any]]:
    """Reject rollback if destination diverged from post-promotion state recorded in apply journal."""
    journal = plan.get("apply_journal") or {}
    post = journal.get("post_promotion_targeting") or {}
    post_defaults = journal.get("post_promotion_defaults") or {}
    conflicts: list[dict[str, Any]] = []

    if not journal:
        # Legacy: compare defaults to planned "after" only
        live_flags = discover_full_state(ctx, dest_key, feature_scope=plan_feature_scope_from_plan(plan))
        for bundle in plan.get("operations_bundle", []):
            feat = bundle["feature"]
            planned = bundle.get("after", {})
            cur = live_flags.flags.get(feat)
            if cur and (
                cur.enabled != planned.get("enabled")
                or not equivalent_value(cur.value, planned.get("value"))
            ):
                conflicts.append(
                    {
                        "feature": feat,
                        "reason": "default_state_changed_since_promotion",
                    }
                )
        for bundle in plan.get("segment_operations_bundle", []):
            feat, seg = bundle["feature"], bundle["segment"]
            planned = bundle.get("after")
            current = _find_segment_override(live_flags, feat, seg)
            if not _overrides_match(planned, current):
                conflicts.append(
                    {
                        "feature": feat,
                        "segment": seg,
                        "reason": "segment_override_changed_since_promotion",
                    }
                )
        return conflicts

    live_flags = discover_full_state(ctx, dest_key, feature_scope=plan_feature_scope_from_plan(plan))
    for feat, snap in post_defaults.items():
        cur = live_flags.flags.get(feat)
        if not cur:
            conflicts.append({"feature": feat, "reason": "feature_missing"})
            continue
        if cur.enabled != snap.get("enabled") or not equivalent_value(cur.value, snap.get("value")):
            conflicts.append({"feature": feat, "reason": "default_state_changed_since_promotion"})

    for feat, segs in post.items():
        for seg_name, snap in segs.items():
            current = _find_segment_override(live_flags, feat, seg_name)
            if not _overrides_match(snap, current.to_dict() if current else None):
                conflicts.append(
                    {
                        "feature": feat,
                        "segment": seg_name,
                        "reason": "segment_override_changed_since_promotion",
                    }
                )
    return conflicts


def plan_feature_scope_from_plan(plan: dict[str, Any]) -> set[str] | None:
    scope: set[str] = set()
    for bundle in plan.get("operations_bundle", []):
        scope.add(bundle.get("feature"))
    for bundle in plan.get("segment_operations_bundle", []):
        scope.add(bundle.get("feature"))
    if isinstance(plan.get("selected_features"), list):
        scope |= set(plan["selected_features"])
    scope.discard(None)
    return scope or None


def _find_segment_override(state, feature: str, segment: str) -> NormalizedOverride | None:
    for o in state.targeting.get(feature, []):
        if o.segment_name == segment:
            return o
    return None


def _overrides_match(expected: dict[str, Any] | None, actual: dict[str, Any] | None) -> bool:
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False
    ex = _norm_override_from_dict(expected.get("feature", ""), expected)
    ac = _norm_override_from_dict(actual.get("feature", ""), actual)
    if not ex or not ac:
        return False
    return targeting_fingerprint([ex]) == targeting_fingerprint([ac])


def execute_rollback(
    plan: dict[str, Any],
    ctx: CLIContext,
    dest_key: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=dest_key,
        config_path=ctx.config_path,
    )
    executed: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for op in rollback_operations_for_plan(plan):
        if op.get("unsupported") or not op.get("cli"):
            failures.append({**op, "error": op.get("reason", "unsupported_rollback_op")})
            continue
        args = list(op["cli"])
        if "--yes" not in args:
            args.append("--yes")
        try:
            run_flagsmith(args, ctx=sub)
            executed.append(op)
        except Exception as exc:  # noqa: BLE001
            failures.append({**op, "error": str(exc)})
            break
    return executed, failures


def verify_rollback(
    plan: dict[str, Any],
    ctx: CLIContext,
    dest_key: str,
) -> list[dict[str, Any]]:
    """Re-fetch destination and compare to rollback targets."""
    mismatches: list[dict[str, Any]] = []
    scope = plan_feature_scope_from_plan(plan)
    live = discover_full_state(ctx, dest_key, feature_scope=scope)

    for bundle in plan.get("operations_bundle", []):
        feat = bundle["feature"]
        before = bundle.get("before", {})
        journal = plan.get("apply_journal") or {}
        if journal and not any(
            a.get("feature") == feat
            and a.get("op") in ("flag_enable", "flag_disable", "flag_set_value", "default_restore")
            for a in journal.get("applied", [])
        ):
            continue
        if not journal and feat not in {b["feature"] for b in plan.get("operations_bundle", [])}:
            pass
        cur = live.flags.get(feat)
        if not cur:
            mismatches.append({"feature": feat, "error": "missing_after_rollback"})
            continue
        if cur.enabled != before.get("enabled") or not equivalent_value(cur.value, before.get("value")):
            mismatches.append(
                {
                    "feature": feat,
                    "expected": before,
                    "actual": cur.to_dict(),
                }
            )

    for bundle in plan.get("segment_operations_bundle", []):
        feat, seg = bundle["feature"], bundle["segment"]
        journal = plan.get("apply_journal") or {}
        if journal and not any(
            a.get("feature") == feat
            and a.get("segment") == seg
            and a.get("op") == "segment_override_sync"
            for a in journal.get("applied", [])
        ):
            continue
        before = bundle.get("before")
        cur = _find_segment_override(live, feat, seg)
        if before is None:
            if cur is not None:
                mismatches.append(
                    {"feature": feat, "segment": seg, "error": "override_should_be_deleted", "actual": cur.to_dict()}
                )
        elif not cur or not _overrides_match(before, cur.to_dict()):
            mismatches.append(
                {
                    "feature": feat,
                    "segment": seg,
                    "expected": before,
                    "actual": cur.to_dict() if cur else None,
                }
            )

    # Preserved targeting unchanged (untouched features in snapshot)
    snap = plan.get("destination_targeting_snapshot_at_plan") or {}
    touched = {b["feature"] for b in plan.get("segment_operations_bundle", [])}
    for feat, rows in snap.items():
        if feat in touched:
            continue
        expected = [
            _norm_override_from_dict(feat, r)
            for r in rows
            if _norm_override_from_dict(feat, r)
        ]
        if targeting_fingerprint(expected) != targeting_fingerprint(live.targeting.get(feat, [])):
            mismatches.append({"feature": feat, "error": "preserved_targeting_changed_after_rollback"})
    return mismatches


def capture_post_promotion_journal(
    plan: dict[str, Any],
    ctx: CLIContext,
    dest_key: str,
    applied: list[dict[str, Any]],
) -> dict[str, Any]:
    scope = plan_feature_scope_from_plan(plan)
    live = discover_full_state(ctx, dest_key, feature_scope=scope)
    post_defaults: dict[str, Any] = {}
    for bundle in plan.get("operations_bundle", []):
        feat = bundle["feature"]
        if any(a.get("feature") == feat for a in applied):
            cur = live.flags.get(feat)
            if cur:
                post_defaults[feat] = cur.to_dict()

    post_targeting: dict[str, dict[str, Any]] = {}
    for bundle in plan.get("segment_operations_bundle", []):
        feat, seg = bundle["feature"], bundle["segment"]
        if any(
            a.get("feature") == feat
            and a.get("segment") == seg
            and a.get("op") == "segment_override_sync"
            for a in applied
        ):
            cur = _find_segment_override(live, feat, seg)
            if cur:
                post_targeting.setdefault(feat, {})[seg] = cur.to_dict()
    return {
        "post_promotion_defaults": post_defaults,
        "post_promotion_targeting": post_targeting,
        "applied": applied,
    }
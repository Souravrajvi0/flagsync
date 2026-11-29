"""Apply approved plan operations via the Flagsmith CLI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cli import CLIContext, run_flagsmith
from .env_state import discover_full_state
from .env_resolve import is_productionish
from .normalize import equivalent_value
from .rollback_core import capture_post_promotion_journal
from .store import merge_plan, read_plan
from .targeting import targeting_map_fingerprint


@dataclass
class ApplyResult:
    applied: list[dict[str, Any]]
    failures: list[dict[str, Any]]
    stale: bool
    skipped: list[dict[str, Any]]


def validate_approval(
    plan: dict[str, Any],
    *,
    plan_fingerprint: str,
    approve_production: bool,
) -> None:
    expected = plan.get("plan_fingerprint")
    if plan_fingerprint != expected:
        raise RuntimeError(
            f"Plan fingerprint mismatch. Expected {expected}, got {plan_fingerprint}"
        )
    dest = str(plan.get("destination_environment", ""))
    if is_productionish(dest) and not approve_production:
        raise RuntimeError(
            "Destination appears to be production. Pass --approve-production after explicit human review."
        )


def plan_feature_scope(plan: dict[str, Any]) -> set[str] | None:
    scope: set[str] = set()
    selected = plan.get("selected_features")
    if isinstance(selected, list):
        scope |= set(selected)
    scope |= set(plan.get("destination_targeting_snapshot_at_plan", {}).keys())
    for bundle in plan.get("operations_bundle", []):
        scope.add(bundle.get("feature"))
    for bundle in plan.get("segment_operations_bundle", []):
        scope.add(bundle.get("feature"))
    scope.discard(None)
    return scope or None


def destination_stale(plan: dict[str, Any], ctx: CLIContext, dest_key: str) -> tuple[bool, str]:
    live = discover_full_state(ctx, dest_key, feature_scope=plan_feature_scope(plan))
    expected = plan.get("destination_combined_fingerprint_at_plan") or plan.get(
        "destination_fingerprint_at_plan"
    )
    current = live.combined_fingerprint
    if expected != current:
        return True, f"combined fingerprint {current} != plan {expected}"
    return False, ""


def _already_default(dest_state, bundle: dict[str, Any]) -> bool:
    name = bundle["feature"]
    cur = dest_state.flags.get(name)
    expected = bundle.get("after", {})
    if not cur:
        return False
    return cur.enabled == expected.get("enabled") and equivalent_value(cur.value, expected.get("value"))


def apply_plan(
    plan_id: str,
    *,
    plan_fingerprint: str,
    approval_token: str,
    approve_production: bool,
    store_root,
    ctx: CLIContext,
    dest_key: str,
) -> ApplyResult:
    if approval_token not in ("approved", "APPROVED"):
        raise RuntimeError(
            "Apply requires explicit human approval. Obtain user consent, then pass --approval-token approved."
        )
    plan = read_plan(plan_id, store_root)
    validate_approval(plan, plan_fingerprint=plan_fingerprint, approve_production=approve_production)
    stale, reason = destination_stale(plan, ctx, dest_key)
    if stale:
        return ApplyResult([], [{"error": "stale_plan", "detail": reason}], stale=True, skipped=[])

    live_pre = discover_full_state(ctx, dest_key)
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=dest_key,
        config_path=ctx.config_path,
    )
    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    all_bundles = list(plan.get("operations_bundle", [])) + list(
        plan.get("segment_operations_bundle", [])
    )
    for bundle in all_bundles:
        if "feature" in bundle and bundle.get("operations") and _already_default(live_pre, bundle):
            if not any(b is bundle for b in plan.get("segment_operations_bundle", [])):
                skipped.append({"feature": bundle["feature"], "reason": "already_synced"})
                continue
        for op in bundle.get("operations", []):
            args = list(op["cli"])
            if "--yes" not in args:
                args.append("--yes")
            try:
                proc = run_flagsmith(args, ctx=sub)
                applied.append(
                    {
                        "feature": op.get("feature") or bundle.get("feature"),
                        "segment": op.get("segment") or bundle.get("segment"),
                        "op": op.get("op"),
                        "stdout": proc.stdout.strip()[:500],
                    }
                )
            except Exception as exc:  # noqa: BLE001
                failures.append(
                    {
                        "feature": op.get("feature"),
                        "op": op.get("op"),
                        "error": str(exc),
                    }
                )
                if applied:
                    journal = capture_post_promotion_journal(plan, ctx, dest_key, applied)
                    merge_plan(
                        plan_id,
                        {"apply_journal": journal, "apply_partial_failure": True},
                        store_root,
                    )
                return ApplyResult(applied, failures, stale=False, skipped=skipped)

    stale_after, reason = destination_stale(plan, ctx, dest_key)
    if stale_after and not applied:
        return ApplyResult(applied, [{"error": "stale_detected_post_check", "detail": reason}], True, skipped)
    if applied and not failures:
        journal = capture_post_promotion_journal(plan, ctx, dest_key, applied)
        merge_plan(plan_id, {"apply_journal": journal}, store_root)
    return ApplyResult(applied, failures, stale=False, skipped=skipped)


def verify_preserved_targeting(
    plan: dict[str, Any], ctx: CLIContext, dest_key: str
) -> list[dict[str, Any]]:
    """Ensure destination targeting outside explicit segment ops is unchanged."""
    snapshot = plan.get("destination_targeting_snapshot_at_plan") or {}
    if not snapshot:
        return []
    live = discover_full_state(ctx, dest_key)
    touched = {b["feature"] for b in plan.get("segment_operations_bundle", [])}
    problems: list[dict[str, Any]] = []
    for feature, snap in snapshot.items():
        if feature in touched:
            continue
        from .targeting import targeting_fingerprint
        from .targeting import NormalizedOverride

        expected_list = [
            NormalizedOverride(
                kind=o["kind"],
                feature=feature,
                segment_name=o.get("segment_name"),
                segment_id=o.get("segment_id"),
                identifier=o.get("identifier"),
                priority=int(o.get("priority") or 0),
                enabled=bool(o.get("enabled")),
                value=o.get("value"),
                value_type=str(o.get("value_type") or "null"),
            )
            for o in snap
        ]
        if targeting_fingerprint(expected_list) != targeting_fingerprint(
            live.targeting.get(feature, [])
        ):
            problems.append(
                {
                    "feature": feature,
                    "error": "preserved_targeting_changed",
                }
            )
    return problems
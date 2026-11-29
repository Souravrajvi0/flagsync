"""Apply approved plan operations via the Flagsmith CLI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .cli import CLIContext, run_flagsmith
from .discovery import discover_environment
from .env_resolve import is_productionish
from .fingerprint import plan_fingerprint
from .normalize import env_fingerprint, equivalent_value
from .store import read_plan


@dataclass
class ApplyResult:
    applied: list[dict[str, Any]]
    failures: list[dict[str, Any]]
    stale: bool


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
            "Destination appears to be production. Pass --approve-production after human review."
        )


def check_stale(plan: dict[str, Any], ctx: CLIContext, dest_key: str) -> bool:
    current = discover_environment(ctx, dest_key)
    current_fp = env_fingerprint(current)
    return current_fp != plan.get("destination_fingerprint_at_plan")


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
            "Apply requires explicit human approval: --approval-token approved"
        )
    plan = read_plan(plan_id, store_root)
    validate_approval(plan, plan_fingerprint=plan_fingerprint, approve_production=approve_production)
    if check_stale(plan, ctx, dest_key):
        return ApplyResult([], [{"error": "stale_plan", "detail": "Destination changed since planning"}], stale=True)
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=dest_key,
        config_path=ctx.config_path,
    )
    applied: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for bundle in plan.get("operations_bundle", []):
        for op in bundle.get("operations", []):
            args = list(op["cli"])
            if "--yes" not in args:
                args.append("--yes")
            try:
                proc = run_flagsmith(args, ctx=sub)
                applied.append(
                    {
                        "feature": op.get("feature"),
                        "op": op.get("op"),
                        "stdout": proc.stdout.strip()[:500],
                    }
                )
            except Exception as exc:  # noqa: BLE001 — report and stop mutations
                failures.append({"feature": op.get("feature"), "op": op.get("op"), "error": str(exc)})
                return ApplyResult(applied, failures, stale=False)
    return ApplyResult(applied, failures, stale=False)


def no_op_if_already_synced(
    plan: dict[str, Any], ctx: CLIContext, dest_key: str
) -> list[str]:
    """Return feature names that would be unnecessary writes."""
    dest = discover_environment(ctx, dest_key)
    skip: list[str] = []
    for bundle in plan.get("operations_bundle", []):
        after = bundle.get("after", {})
        name = bundle.get("feature")
        if not name or name not in dest:
            continue
        cur = dest[name]
        if cur.enabled == after.get("enabled") and equivalent_value(cur.value, after.get("value")):
            skip.append(name)
    return skip
#!/usr/bin/env python3
"""Rollback from a plan's captured destination snapshot."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.apply_ops import validate_approval  # noqa: E402
from _flagsync.cli import CLIContext, run_flagsmith  # noqa: E402
from _flagsync.discovery import discover_environment  # noqa: E402
from _flagsync.normalize import equivalent_value  # noqa: E402
from _flagsync.store import read_plan, utc_now_iso, write_plan  # noqa: E402


def main() -> int:
    p = base_parser("Rollback using plan rollback_snapshot")
    p.add_argument("--plan-id", required=True)
    p.add_argument("--plan-fingerprint", required=True)
    p.add_argument("--approval-token", required=True)
    p.add_argument("--approve-production", action="store_true")
    args = p.parse_args()
    plan = read_plan(args.plan_id, args.store_root)
    validate_approval(
        plan,
        plan_fingerprint=args.plan_fingerprint,
        approve_production=args.approve_production,
    )
    if args.approval_token not in ("approved", "APPROVED"):
        emit({"ok": False, "error": "approval required"}, args)
        return 2
    ctx = ctx_from_args(args)
    dest_key = plan.get("_keys", {}).get("destination")
    live = discover_environment(ctx, dest_key)
    snapshot = plan.get("rollback_snapshot", {})
    conflicts = []
    for name, snap in snapshot.items():
        cur = live.get(name)
        if not cur:
            continue
        planned_after = next(
            (b.get("after") for b in plan.get("operations_bundle", []) if b.get("feature") == name),
            None,
        )
        if planned_after and (
            cur.enabled != planned_after.get("enabled")
            or not equivalent_value(cur.value, planned_after.get("value"))
        ):
            conflicts.append({"feature": name, "reason": "destination changed since promotion"})
    if conflicts:
        emit({"ok": False, "stale": True, "conflicts": conflicts}, args)
        return 3
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=dest_key,
        config_path=ctx.config_path,
    )
    ops = []
    for name, snap in snapshot.items():
        enabled = snap.get("enabled", False)
        args_cli = ["flag", "update", name, "--enable" if enabled else "--disable"]
        ops.append(args_cli)
        run_flagsmith(args_cli + ["--yes"], ctx=sub)
        val = snap.get("value")
        if val is not None and val != "":
            run_flagsmith(["flag", "update", name, "--value", str(val), "--yes"], ctx=sub)
    rollback_plan = {
        "plan_id": plan["plan_id"] + "-rollback",
        "parent_plan_id": plan["plan_id"],
        "rolled_back_at": utc_now_iso(),
        "operations": ops,
    }
    write_plan({**plan, **rollback_plan}, args.store_root)
    emit({"ok": True, "restored_features": list(snapshot.keys())}, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
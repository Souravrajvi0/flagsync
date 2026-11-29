#!/usr/bin/env python3
"""Rollback from a plan's captured destination snapshot."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.apply_ops import validate_approval  # noqa: E402
from _flagsync.rollback_core import (  # noqa: E402
    detect_rollback_conflicts,
    execute_rollback,
    rollback_operations_for_plan,
    verify_rollback,
)
from _flagsync.store import merge_plan, read_plan, utc_now_iso  # noqa: E402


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
        emit({"ok": False, "error": "Explicit human approval required before rollback"}, args)
        return 2
    ctx = ctx_from_args(args)
    dest_key = plan.get("_keys", {}).get("destination")
    if not dest_key:
        emit({"ok": False, "error": "missing destination key"}, args)
        return 2

    restore_ops = rollback_operations_for_plan(plan)
    if not restore_ops:
        emit(
            {
                "ok": False,
                "complete": False,
                "error": "no_rollback_operations",
                "detail": "Nothing to restore (empty journal / no applied ops)",
            },
            args,
        )
        return 4

    conflicts = detect_rollback_conflicts(plan, ctx, dest_key)
    if conflicts:
        emit(
            {
                "ok": False,
                "complete": False,
                "stale": True,
                "conflicts": conflicts,
                "message": "Rollback blocked — destination changed since promotion; require new recovery plan",
            },
            args,
        )
        return 3

    executed, failures = execute_rollback(plan, ctx, dest_key)
    mismatches = verify_rollback(plan, ctx, dest_key)
    complete = not failures and not mismatches
    payload = {
        "ok": complete,
        "complete": complete,
        "restored_operations": executed,
        "failures": failures,
        "verification_mismatches": mismatches,
        "not_atomic": "Partial rollback possible; not a distributed lock",
    }
    if complete:
        merge_plan(
            args.plan_id,
            {"rollback_completed_at": utc_now_iso(), "rollback_operations": executed},
            args.store_root,
        )
    emit(payload, args)
    return 0 if complete else 5


if __name__ == "__main__":
    raise SystemExit(main())
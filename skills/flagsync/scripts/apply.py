#!/usr/bin/env python3
"""Apply an approved FlagSync plan."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.apply_ops import apply_plan  # noqa: E402
from _flagsync.store import read_plan  # noqa: E402


def main() -> int:
    p = base_parser("Apply an approved FlagSync plan (mutating)")
    p.add_argument("--plan-id", required=True)
    p.add_argument("--plan-fingerprint", required=True)
    p.add_argument("--approval-token", required=True, help="Must be 'approved' after human review")
    p.add_argument("--approve-production", action="store_true")
    args = p.parse_args()
    ctx = ctx_from_args(args)
    plan = read_plan(args.plan_id, args.store_root)
    dest_key = plan.get("_keys", {}).get("destination")
    if not dest_key:
        emit({"ok": False, "error": "Plan missing destination key metadata"}, args)
        return 2
    result = apply_plan(
        args.plan_id,
        plan_fingerprint=args.plan_fingerprint,
        approval_token=args.approval_token,
        approve_production=args.approve_production,
        store_root=args.store_root,
        ctx=ctx,
        dest_key=dest_key,
    )
    payload = {
        "ok": not result.failures and not result.stale,
        "stale": result.stale,
        "applied": result.applied,
        "skipped": result.skipped,
        "failures": result.failures,
    }
    emit(payload, args)
    return 0 if payload["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
"""Verify destination matches an approved plan."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.discovery import discover_environment  # noqa: E402
from _flagsync.normalize import equivalent_value  # noqa: E402
from _flagsync.store import read_plan  # noqa: E402


def main() -> int:
    p = base_parser("Verify plan results against live destination")
    p.add_argument("--plan-id", required=True)
    args = p.parse_args()
    ctx = ctx_from_args(args)
    plan = read_plan(args.plan_id, args.store_root)
    dest_key = plan.get("_keys", {}).get("destination")
    if not dest_key:
        emit({"ok": False, "error": "missing destination key"}, args)
        return 2
    live = discover_environment(ctx, dest_key)
    mismatches = []
    for bundle in plan.get("operations_bundle", []):
        name = bundle["feature"]
        expected = bundle.get("after", {})
        cur = live.get(name)
        if not cur:
            mismatches.append({"feature": name, "error": "missing on destination"})
            continue
        if cur.enabled != expected.get("enabled") or not equivalent_value(cur.value, expected.get("value")):
            mismatches.append(
                {
                    "feature": name,
                    "expected": expected,
                    "actual": cur.to_dict(),
                }
            )
    unrelated_ok = True
    for name, snap in plan.get("destination_snapshot_at_plan", {}).items():
        if any(b["feature"] == name for b in plan.get("operations_bundle", [])):
            continue
        cur = live.get(name)
        if not cur:
            continue
        if cur.enabled != snap.get("enabled") or not equivalent_value(cur.value, snap.get("value")):
            unrelated_ok = False
            mismatches.append({"feature": name, "error": "unrelated flag drifted", "actual": cur.to_dict()})
    payload = {
        "ok": not mismatches,
        "unrelated_ok": unrelated_ok,
        "mismatches": mismatches,
        "evaluation_note": "Use `flagsmith evaluate` for SDK-level checks; config match ≠ app behaviour",
    }
    emit(payload, args)
    return 0 if payload["ok"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
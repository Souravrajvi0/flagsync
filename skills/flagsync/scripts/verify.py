#!/usr/bin/env python3
"""Verify destination matches an approved plan."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.apply_ops import verify_preserved_targeting  # noqa: E402
from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.cli import CLIContext, run_json  # noqa: E402
from _flagsync.env_state import discover_full_state  # noqa: E402
from _flagsync.normalize import equivalent_value  # noqa: E402
from _flagsync.store import read_plan  # noqa: E402
from _flagsync.targeting import targeting_fingerprint  # noqa: E402


def main() -> int:
    p = base_parser("Verify plan results against live destination")
    p.add_argument("--plan-id", required=True)
    p.add_argument("--identity", help="Optional identity for flagsmith evaluate")
    args = p.parse_args()
    ctx = ctx_from_args(args)
    plan = read_plan(args.plan_id, args.store_root)
    dest_key = plan.get("_keys", {}).get("destination")
    if not dest_key:
        emit({"ok": False, "error": "missing destination key"}, args)
        return 2
    live = discover_full_state(ctx, dest_key)
    mismatches = []
    for bundle in plan.get("operations_bundle", []):
        name = bundle["feature"]
        expected = bundle.get("after", {})
        cur = live.flags.get(name)
        if not cur:
            mismatches.append({"feature": name, "error": "missing on destination"})
            continue
        if cur.enabled != expected.get("enabled") or not equivalent_value(cur.value, expected.get("value")):
            mismatches.append(
                {"feature": name, "expected": expected, "actual": cur.to_dict()}
            )
    for bundle in plan.get("segment_operations_bundle", []):
        feat = bundle["feature"]
        seg = bundle["segment"]
        expected = bundle.get("after", {})
        current = next(
            (o for o in live.targeting.get(feat, []) if o.segment_name == seg),
            None,
        )
        if not current:
            mismatches.append({"feature": feat, "segment": seg, "error": "override missing"})
            continue
        if (
            current.enabled != expected.get("enabled")
            or not equivalent_value(current.value, expected.get("value"))
        ):
            mismatches.append(
                {
                    "feature": feat,
                    "segment": seg,
                    "expected": expected,
                    "actual": current.to_dict(),
                }
            )

    preserved_issues = verify_preserved_targeting(plan, ctx, dest_key)
    mismatches.extend(preserved_issues)

    evaluations = {}
    if args.identity:
        try:
            sub = CLIContext(
                api_url=ctx.api_url,
                sdk_api_url=ctx.sdk_api_url,
                project=ctx.project,
                organisation=ctx.organisation,
                environment_key=dest_key,
                config_path=ctx.config_path,
            )
            evaluations["identity"] = run_json(
                ["evaluate", "--identity", args.identity],
                ctx=sub,
            )
        except Exception as exc:  # noqa: BLE001
            evaluations["error"] = str(exc)

    payload = {
        "ok": not mismatches,
        "mismatches": mismatches,
        "targeting_fingerprint": live.targeting_fingerprint,
        "evaluations": evaluations,
        "evaluation_note": "Config verification ≠ application-level behavioural testing",
    }
    emit(payload, args)
    return 0 if payload["ok"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
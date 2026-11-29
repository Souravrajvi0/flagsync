#!/usr/bin/env python3
"""Read-only environment comparison."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.compare import compact_report, compare_flags_with_targeting, filter_features_by_patterns  # noqa: E402
from _flagsync.discovery import fetch_flags  # noqa: E402
from _flagsync.env_state import discover_full_state  # noqa: E402
from _flagsync.preflight_core import assert_environments_distinct, run_preflight  # noqa: E402


def main() -> int:
    p = base_parser("Compare two Flagsmith environments (read-only)")
    p.add_argument("--source", required=True)
    p.add_argument("--destination", required=True)
    p.add_argument("--features", nargs="*", help="Exact feature names to include")
    p.add_argument("--match", nargs="*", help="Substring/pattern filters (checkout, payment, …)")
    args = p.parse_args()
    ctx = ctx_from_args(args)
    pre = run_preflight(ctx)
    if not pre.ok:
        emit({"ok": False, "errors": pre.errors}, args)
        return 2
    assert pre.project
    try:
        src_env, dst_env = assert_environments_distinct(
            args.source, args.destination, pre.environments
        )
    except RuntimeError as exc:
        emit({"ok": False, "error": str(exc)}, args)
        return 2
    name_pool = {
        str(r.get("feature"))
        for r in fetch_flags(ctx, src_env.api_key) + fetch_flags(ctx, dst_env.api_key)
        if r.get("feature")
    }
    selected: set[str] = set(args.features or [])
    if args.match:
        selected |= filter_features_by_patterns(name_pool, list(args.match))
    scope = selected if selected else None
    src_state = discover_full_state(ctx, src_env.api_key, feature_scope=scope)
    dst_state = discover_full_state(ctx, dst_env.api_key, feature_scope=scope)
    src_flags, dst_flags = src_state.flags, dst_state.flags
    diffs, targeting_diffs = compare_flags_with_targeting(
        src_flags,
        dst_flags,
        src_state.targeting,
        dst_state.targeting,
        features=selected or None,
    )
    payload = {
        "source": src_env.name,
        "destination": dst_env.name,
        "source_targeting_fingerprint": src_state.targeting_fingerprint,
        "destination_targeting_fingerprint": dst_state.targeting_fingerprint,
        "diff_count": len(diffs),
        "targeting_diff_count": len(targeting_diffs),
        "targeting_diffs": targeting_diffs,
        "diffs": [
            {
                "feature": d.feature,
                "kind": d.kind.value,
                "detail": d.detail,
                "source": d.source,
                "destination": d.destination,
            }
            for d in diffs
        ],
        "summary": compact_report(diffs),
    }
    if not args.json:
        payload["message"] = payload["summary"]
    emit(payload, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
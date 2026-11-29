#!/usr/bin/env python3
"""Read-only environment comparison."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.compare import compact_report, compare_flags, filter_features_by_patterns  # noqa: E402
from _flagsync.discovery import discover_environment  # noqa: E402
from _flagsync.env_resolve import resolve_environment_name  # noqa: E402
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
    src_env, dst_env = assert_environments_distinct(args.source, args.destination, pre.environments)
    src_flags = discover_environment(ctx, src_env.api_key)
    dst_flags = discover_environment(ctx, dst_env.api_key)
    selected: set[str] | None = set(args.features) if args.features else None
    if args.match:
        patterns = set(filter_features_by_patterns(set(src_flags) | set(dst_flags), args.match))
        selected = patterns if selected is None else selected & patterns
    diffs = compare_flags(src_flags, dst_flags, features=selected)
    payload = {
        "source": src_env.name,
        "destination": dst_env.name,
        "diff_count": len(diffs),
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
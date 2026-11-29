#!/usr/bin/env python3
"""Generate a promotion plan (dry-run; no remote mutations)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.compare import compare_flags_with_targeting, filter_features_by_patterns  # noqa: E402
from _flagsync.discovery import fetch_flags  # noqa: E402
from _flagsync.env_state import discover_full_state  # noqa: E402
from _flagsync.env_resolve import instance_label  # noqa: E402
from _flagsync.plan_builder import build_plan  # noqa: E402
from _flagsync.preflight_core import assert_environments_distinct, run_preflight  # noqa: E402
from _flagsync.store import write_plan  # noqa: E402


def main() -> int:
    p = base_parser("Create FlagSync promotion plan")
    p.add_argument("--source", required=True)
    p.add_argument("--destination", required=True)
    p.add_argument("--features", nargs="*")
    p.add_argument("--match", nargs="*")
    p.add_argument("--exclude", nargs="*", default=[])
    p.add_argument(
        "--sync-segment",
        nargs="*",
        default=[],
        help="Promote segment override feature:segment_name (environment-level only)",
    )
    args = p.parse_args()
    ctx = ctx_from_args(args)
    pre = run_preflight(ctx)
    if not pre.ok or not pre.project:
        emit({"ok": False, "errors": pre.errors}, args)
        return 2
    src_env, dst_env = assert_environments_distinct(args.source, args.destination, pre.environments)
    name_pool = {
        str(r.get("feature"))
        for r in fetch_flags(ctx, src_env.api_key) + fetch_flags(ctx, dst_env.api_key)
        if r.get("feature")
    }
    selected: set[str] = set(args.features or [])
    if args.match:
        selected |= filter_features_by_patterns(name_pool, list(args.match))
    sync_segments = []
    if args.sync_segment:
        from _flagsync.targeting import parse_sync_segment_specs

        sync_segments = parse_sync_segment_specs(args.sync_segment)
        for feat, _ in sync_segments:
            selected.add(feat)
    scope: set[str] | None = selected if selected else None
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
    plan = build_plan(
        instance=instance_label(ctx.api_url),
        project_id=pre.project.project_id,
        project_name=pre.project.project_name,
        source_env=src_env.name,
        source_key=src_env.api_key,
        dest_env=dst_env.name,
        dest_key=dst_env.api_key,
        source_flags=src_flags,
        dest_flags=dst_flags,
        diffs=diffs,
        selected_features=selected,
        exclude=set(args.exclude or []),
        source_targeting=src_state.targeting,
        dest_targeting=dst_state.targeting,
        targeting_diffs=targeting_diffs,
        sync_segments=sync_segments,
        ctx=ctx,
    )
    path = write_plan(plan, args.store_root)
    public = {k: v for k, v in plan.items() if k != "_keys"}
    public["plan_path"] = str(path)
    emit(public, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
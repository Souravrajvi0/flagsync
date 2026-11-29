#!/usr/bin/env python3
"""Generate a promotion plan (dry-run; no remote mutations)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.compare import compare_flags, filter_features_by_patterns  # noqa: E402
from _flagsync.discovery import discover_environment  # noqa: E402
from _flagsync.env_resolve import instance_label, resolve_environment_name  # noqa: E402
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
    args = p.parse_args()
    ctx = ctx_from_args(args)
    pre = run_preflight(ctx)
    if not pre.ok or not pre.project:
        emit({"ok": False, "errors": pre.errors}, args)
        return 2
    src_env, dst_env = assert_environments_distinct(args.source, args.destination, pre.environments)
    src_flags = discover_environment(ctx, src_env.api_key)
    dst_flags = discover_environment(ctx, dst_env.api_key)
    selected: set[str] = set(args.features or [])
    if args.match:
        selected |= filter_features_by_patterns(set(src_flags) | set(dst_flags), list(args.match))
    if not selected and not args.features and not args.match:
        selected = set()
    diffs = compare_flags(src_flags, dst_flags, features=selected or None)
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
    )
    path = write_plan(plan, args.store_root)
    public = {k: v for k, v in plan.items() if k != "_keys"}
    public["plan_path"] = str(path)
    emit(public, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
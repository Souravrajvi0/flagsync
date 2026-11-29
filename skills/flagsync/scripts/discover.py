#!/usr/bin/env python3
"""Discover and normalize one environment."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.discovery import discover_environment  # noqa: E402
from _flagsync.env_resolve import resolve_environment_name  # noqa: E402
from _flagsync.normalize import env_fingerprint, env_snapshot_dict  # noqa: E402
from _flagsync.preflight_core import run_preflight  # noqa: E402


def main() -> int:
    p = base_parser("FlagSync discovery")
    p.add_argument("--environment", required=True, help="Environment name or SDK key")
    args = p.parse_args()
    ctx = ctx_from_args(args)
    pre = run_preflight(ctx)
    if not pre.ok or not pre.project:
        emit({"ok": False, "errors": pre.errors}, args)
        return 2
    env = resolve_environment_name(args.environment, pre.environments)
    flags = discover_environment(ctx, env.api_key)
    payload = {
        "environment": env.name,
        "environment_id": env.id,
        "feature_count": len(flags),
        "fingerprint": env_fingerprint(flags),
        "flags": env_snapshot_dict(flags),
    }
    emit(payload, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
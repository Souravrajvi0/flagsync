#!/usr/bin/env python3
"""FlagSync preflight checks."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, ctx_from_args, emit  # noqa: E402
from _flagsync.preflight_core import run_preflight  # noqa: E402


def main() -> int:
    args = base_parser("FlagSync preflight").parse_args()
    ctx = ctx_from_args(args)
    report = run_preflight(ctx)
    emit(report.to_dict(), args)
    return 0 if report.ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
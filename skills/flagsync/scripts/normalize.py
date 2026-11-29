#!/usr/bin/env python3
"""Normalize a flag list JSON file (offline)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from _flagsync.args import base_parser, emit  # noqa: E402
from _flagsync.normalize import env_fingerprint, env_snapshot_dict, normalize_environment  # noqa: E402


def main() -> int:
    p = base_parser("Normalize Flagsmith flag list JSON")
    p.add_argument("input", type=Path, help="JSON file from `flagsmith flag list --json`")
    args = p.parse_args()
    raw = json.loads(args.input.read_text(encoding="utf-8"))
    flags = normalize_environment(raw)
    emit({"fingerprint": env_fingerprint(flags), "flags": env_snapshot_dict(flags)}, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
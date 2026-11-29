#!/usr/bin/env python3
"""FlagSync unified entrypoint for coding agents."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    p = argparse.ArgumentParser(description="FlagSync workflow driver")
    p.add_argument("command", choices=["preflight", "compare", "plan", "apply", "verify", "rollback"])
    p.add_argument("args", nargs=argparse.REMAINDER, help="Arguments passed to the underlying script")
    ns = p.parse_args()
    if ns.args and ns.args[0] == "--":
        ns.args = ns.args[1:]
    script = ROOT / f"{ns.command}.py"
    proc = subprocess.run([sys.executable, str(script), *ns.args], check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
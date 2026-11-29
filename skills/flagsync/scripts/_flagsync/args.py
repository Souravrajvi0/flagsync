"""Shared CLI argument parsing for FlagSync scripts."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .cli import CLIContext


def base_parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--config-path", default=os.environ.get("FLAGSMITH_CONFIG_PATH"))
    p.add_argument("--api-url", default=os.environ.get("FLAGSMITH_API_URL"))
    p.add_argument("--sdk-api-url", default=os.environ.get("FLAGSMITH_SDK_API_URL"))
    p.add_argument("--project", default=os.environ.get("FLAGSMITH_PROJECT"))
    p.add_argument("--organisation", default=os.environ.get("FLAGSMITH_ORGANISATION"))
    p.add_argument("--store-root", type=Path, default=Path(os.environ.get("FLAGSYNC_HOME", Path.home() / ".flagsync")))
    p.add_argument("--json", action="store_true", help="Emit JSON on stdout")
    return p


def ctx_from_args(args: argparse.Namespace) -> CLIContext:
    return CLIContext(
        api_url=args.api_url or "https://api.flagsmith.com",
        sdk_api_url=args.sdk_api_url,
        project=args.project,
        organisation=args.organisation,
        environment_key=None,
        config_path=args.config_path,
    )


def emit(obj, args: argparse.Namespace) -> None:
    if args.json:
        json.dump(obj, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    else:
        if isinstance(obj, dict) and "message" in obj:
            sys.stdout.write(str(obj["message"]) + "\n")
        else:
            json.dump(obj, sys.stdout, indent=2)
            sys.stdout.write("\n")
"""Local plan and rollback storage (never commit .flagsync/)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .redact import redact_obj

DEFAULT_ROOT = Path(os.environ.get("FLAGSYNC_HOME", Path.home() / ".flagsync"))


def plan_dir(root: Path | None = None) -> Path:
    d = (root or DEFAULT_ROOT) / "plans"
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_plan(plan: dict[str, Any], root: Path | None = None) -> Path:
    plan_id = plan["plan_id"]
    path = plan_dir(root) / f"{plan_id}.json"
    safe = redact_obj(plan)
    path.write_text(json.dumps(safe, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def merge_plan(plan_id: str, patch: dict[str, Any], root: Path | None = None) -> Path:
    plan = read_plan(plan_id, root)
    plan.update(patch)
    return write_plan(plan, root)


def read_plan(plan_id: str, root: Path | None = None) -> dict[str, Any]:
    path = plan_dir(root) / f"{plan_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Plan {plan_id} not found at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def list_plans(root: Path | None = None) -> list[str]:
    d = plan_dir(root)
    return sorted(p.stem for p in d.glob("*.json"))


def latest_plan_id(root: Path | None = None) -> str | None:
    ids = list_plans(root)
    return ids[-1] if ids else None


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
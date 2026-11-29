"""Shared live Flagsmith sandbox configuration."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

ENV_FILE = Path("/home/ec2-user/flagsmith-validate/.env")
SOURCE_ENV = "FlagSync Source"
TARGET_ENV = "FlagSync Target"


def _load_env() -> dict[str, str]:
    if not ENV_FILE.is_file():
        pytest.skip("flagsmith-validate .env not present")
    out: dict[str, str] = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k] = v
    return out


@pytest.fixture(scope="session")
def flagsmith_env() -> dict[str, str]:
    secrets = _load_env()
    env = os.environ.copy()
    env["FLAGSMITH_API_URL"] = "http://127.0.0.1:8000"
    # Self-hosted: SDK base must not include /api/v1 (CLI appends paths; /api/v1 yields HTTP 405/HTML).
    env["FLAGSMITH_SDK_API_URL"] = "http://127.0.0.1:8000"
    env["FLAGSMITH_API_KEY_127_0_0_1_8000"] = secrets.get("FLAGSMITH_MASTER_KEY", "")
    env["FLAGSMITH_PROJECT"] = secrets.get("FLAGSMITH_PROJECT_ID", "1")
    return env


@pytest.fixture(scope="session")
def scripts_root() -> Path:
    return Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"


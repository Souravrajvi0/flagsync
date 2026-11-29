"""Live Flagsmith integration (requires local self-hosted instance + Master API key env)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills" / "flagsync" / "scripts"
ENV_FILE = Path("/home/ec2-user/flagsmith-validate/.env")


def _load_env() -> dict[str, str]:
    if not ENV_FILE.is_file():
        pytest.skip("flagsmith-validate .env not present on this VM")
    out: dict[str, str] = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k] = v
    return out


def _runner(extra_env: dict[str, str] | None = None):
    env = os.environ.copy()
    secrets = _load_env()
    env["FLAGSMITH_API_URL"] = "http://127.0.0.1:8000"
    env["FLAGSMITH_SDK_API_URL"] = "http://127.0.0.1:8000/api/v1/"
    env["FLAGSMITH_API_KEY_127_0_0_1_8000"] = secrets.get("FLAGSMITH_MASTER_KEY", "")
    env["FLAGSMITH_PROJECT"] = secrets.get("FLAGSMITH_PROJECT_ID", "1")
    if extra_env:
        env.update(extra_env)

    def run(script: str, *args: str) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(SCRIPTS / script), *args, "--json"]
        return subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)

    return run


@pytest.mark.integration
def test_read_only_compare_makes_no_remote_changes():
    run = _runner()
    before = run("discover.py", "--environment", "Development")
    assert before.returncode == 0, before.stderr
    fp_before = json.loads(before.stdout)["fingerprint"]
    cmp = run("compare.py", "--source", "Development", "--destination", "Production", "--match", "payment")
    assert cmp.returncode == 0, cmp.stderr
    after = run("discover.py", "--environment", "Development")
    assert json.loads(after.stdout)["fingerprint"] == fp_before


@pytest.mark.integration
def test_plan_and_apply_guards():
    run = _runner()
    with tempfile.TemporaryDirectory() as tmp:
        env = {"FLAGSYNC_HOME": tmp}
        os.environ["FLAGSYNC_HOME"] = tmp
        plan = run("plan.py", "--source", "Development", "--destination", "Production", "--features", "test1", "--store-root", tmp)
        assert plan.returncode == 0, plan.stderr
        data = json.loads(plan.stdout)
        plan_id = data["plan_id"]
        fp = data["plan_fingerprint"]
        deny = run(
            "apply.py",
            "--plan-id",
            plan_id,
            "--plan-fingerprint",
            fp,
            "--approval-token",
            "no",
            "--store-root",
            tmp,
        )
        assert deny.returncode != 0
        # Stale fingerprint should fail validation inside apply when wrong fp
        bad = run(
            "apply.py",
            "--plan-id",
            plan_id,
            "--plan-fingerprint",
            "0" * 64,
            "--approval-token",
            "approved",
            "--approve-production",
            "--store-root",
            tmp,
        )
        assert bad.returncode != 0
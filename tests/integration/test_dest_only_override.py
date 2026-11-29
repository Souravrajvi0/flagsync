"""Ensure destination-only segment overrides are preserved on default promotion."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
SOURCE = "FlagSync Source"
TARGET = "FlagSync Target"


def _run(env: dict, script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args, "--json"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


@pytest.mark.integration
def test_dest_only_segment_untouched_after_promotion(flagsmith_env):
    env = dict(flagsmith_env)
    with tempfile.TemporaryDirectory() as tmp:
        env["FLAGSYNC_HOME"] = tmp
        plan_proc = _run(
            env,
            "plan.py",
            "--source",
            SOURCE,
            "--destination",
            TARGET,
            "--features",
            "fraud_detection",
            "--store-root",
            tmp,
        )
        assert plan_proc.returncode == 0, plan_proc.stderr
        plan = json.loads(plan_proc.stdout)
        before = plan.get("destination_targeting_snapshot_at_plan", {}).get("payment_v2", [])
        dest_only = [o for o in before if o.get("segment_name") == "flagsync_dest_only_staging"]
        if not dest_only:
            pytest.skip("payment_v2 dest-only override not configured on sandbox")
        apply_proc = _run(
            env,
            "apply.py",
            "--plan-id",
            plan["plan_id"],
            "--plan-fingerprint",
            plan["plan_fingerprint"],
            "--approval-token",
            "approved",
            "--store-root",
            tmp,
        )
        assert json.loads(apply_proc.stdout).get("ok") or apply_proc.returncode == 0
        verify_proc = _run(
            env,
            "verify.py",
            "--plan-id",
            plan["plan_id"],
            "--store-root",
            tmp,
        )
        data = json.loads(verify_proc.stdout)
        assert not [m for m in data.get("mismatches", []) if "preserved_targeting" in str(m)]
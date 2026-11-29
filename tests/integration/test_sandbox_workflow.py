"""Live integration against FlagSync Source/Target only (not Production)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from sandbox_helpers import TARGET_KEY, ensure_payment_v2_empty_all_drift

SOURCE = "FlagSync Source"
TARGET = "FlagSync Target"


def _run(scripts: Path, env: dict, script: str, *args: str) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(scripts / script), *args, "--json"]
    return subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)


def _json(proc: subprocess.CompletedProcess) -> dict:
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.fixture
def store_env(flagsmith_env):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(flagsmith_env)
        env["FLAGSYNC_HOME"] = tmp
        yield env, tmp, Path(env.get("SCRIPTS", ""))


@pytest.mark.integration
class TestSandbox:
    def test_rejects_same_environment(self, flagsmith_env, scripts_root):
        proc = _run(
            scripts_root,
            flagsmith_env,
            "compare.py",
            "--source",
            SOURCE,
            "--destination",
            SOURCE,
        )
        assert proc.returncode != 0

    def test_rejects_apply_without_approval(self, flagsmith_env, scripts_root):
        env = dict(flagsmith_env)
        with tempfile.TemporaryDirectory() as tmp:
            env["FLAGSYNC_HOME"] = tmp
            plan = _json(
                _run(
                    scripts_root,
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
            )
            proc = _run(
                scripts_root,
                env,
                "apply.py",
                "--plan-id",
                plan["plan_id"],
                "--plan-fingerprint",
                plan["plan_fingerprint"],
                "--approval-token",
                "denied",
                "--store-root",
                tmp,
            )
            assert proc.returncode != 0

    def test_stale_plan_after_targeting_change(self, flagsmith_env, scripts_root):
        env = dict(flagsmith_env)
        subprocess.run(
            [
                "flagsmith",
                "-e",
                TARGET_KEY,
                "flag",
                "update",
                "payment_v2",
                "--segment",
                "flagsync_empty_all",
                "--enable",
                "--yes",
            ],
            env=env,
            capture_output=True,
        )
        try:
            self._stale_plan_after_targeting_change_body(flagsmith_env, scripts_root, env)
        finally:
            subprocess.run(
                [
                    "flagsmith",
                    "-e",
                    TARGET_KEY,
                    "flag",
                    "update",
                    "payment_v2",
                    "--segment",
                    "flagsync_empty_all",
                    "--disable",
                    "--yes",
                ],
                env=env,
                capture_output=True,
            )

    def _stale_plan_after_targeting_change_body(self, flagsmith_env, scripts_root, env):
        with tempfile.TemporaryDirectory() as tmp:
            env["FLAGSYNC_HOME"] = tmp
            plan = _json(
                _run(
                    scripts_root,
                    env,
                    "plan.py",
                    "--source",
                    SOURCE,
                    "--destination",
                    TARGET,
                    "--features",
                    "payment_v2",
                    "--store-root",
                    tmp,
                )
            )
            # mutate targeting on target without changing defaults count
            subprocess.run(
                [
                    "flagsmith",
                    "-e",
                    "Rez8y9jXxHiSFghPFGHwUj",
                    "flag",
                    "update",
                    "payment_v2",
                    "--segment",
                    "flagsync_empty_all",
                    "--disable",
                    "--yes",
                ],
                env=env,
                capture_output=True,
            )
            proc = _run(
                scripts_root,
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
            data = json.loads(proc.stdout)
            assert data.get("stale") is True

    def test_segment_override_promotion(self, flagsmith_env, scripts_root):
        env = dict(flagsmith_env)
        ensure_payment_v2_empty_all_drift(env)
        with tempfile.TemporaryDirectory() as tmp:
            env["FLAGSYNC_HOME"] = tmp
            plan = _json(
                _run(
                    scripts_root,
                    env,
                    "plan.py",
                    "--source",
                    SOURCE,
                    "--destination",
                    TARGET,
                    "--features",
                    "payment_v2",
                    "--sync-segment",
                    "payment_v2:flagsync_empty_all",
                    "--store-root",
                    tmp,
                )
            )
            assert plan.get("segment_operations_bundle")
            proc = _run(
                scripts_root,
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
            assert json.loads(proc.stdout).get("ok") is True
            verify = _json(
                _run(
                    scripts_root,
                    env,
                    "verify.py",
                    "--plan-id",
                    plan["plan_id"],
                    "--store-root",
                    tmp,
                )
            )
            assert verify.get("ok") is True
            # Leave sandbox restorable for later integration tests (idempotent skip guard).
            import subprocess

            subprocess.run(
                [
                    "flagsmith",
                    "-e",
                    TARGET_KEY,
                    "flag",
                    "update",
                    "payment_v2",
                    "--segment",
                    "flagsync_empty_all",
                    "--disable",
                    "--yes",
                ],
                env=env,
                capture_output=True,
            )

    def test_idempotent_second_apply(self, flagsmith_env, scripts_root):
        env = dict(flagsmith_env)
        with tempfile.TemporaryDirectory() as tmp:
            env["FLAGSYNC_HOME"] = tmp
            plan = _json(
                _run(
                    scripts_root,
                    env,
                    "plan.py",
                    "--source",
                    SOURCE,
                    "--destination",
                    TARGET,
                    "--features",
                    "legacy_checkout",
                    "--store-root",
                    tmp,
                )
            )
            first = _run(
                scripts_root,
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
            first_data = json.loads(first.stdout)
            assert first_data.get("ok") or first_data.get("stale")
            second = _run(
                scripts_root,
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
            # second apply should skip or report stale depending on state
            assert second.returncode in (0, 3)
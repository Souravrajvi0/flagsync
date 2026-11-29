"""Verified rollback for segment and mixed promotions."""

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
    assert proc.returncode == 0, proc.stderr + proc.stdout
    return json.loads(proc.stdout)


def _apply_plan(scripts, env, plan, tmp):
    proc = _run(
        scripts,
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
    return json.loads(proc.stdout)


def _rollback_plan(scripts, env, plan, tmp):
    proc = _run(
        scripts,
        env,
        "rollback.py",
        "--plan-id",
        plan["plan_id"],
        "--plan-fingerprint",
        plan["plan_fingerprint"],
        "--approval-token",
        "approved",
        "--store-root",
        tmp,
    )
    return proc.returncode, json.loads(proc.stdout)


@pytest.mark.integration
class TestVerifiedRollback:
    def test_segment_only_promotion_and_rollback(self, flagsmith_env, scripts_root):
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
            apply_data = _apply_plan(scripts_root, env, plan, tmp)
            assert apply_data.get("ok") is True
            code, rb = _rollback_plan(scripts_root, env, plan, tmp)
            assert rb.get("complete") is True, rb
            assert rb.get("ok") is True
            assert rb.get("verification_mismatches") == []
            assert rb.get("restored_operations")
            assert code == 0

    def test_mixed_default_and_segment_rollback(self, flagsmith_env, scripts_root):
        env = dict(flagsmith_env)
        ensure_payment_v2_empty_all_drift(env)
        subprocess.run(
            [
                "flagsmith",
                "-e",
                TARGET_KEY,
                "flag",
                "update",
                "fraud_detection",
                "--enable",
                "--yes",
            ],
            env=env,
            capture_output=True,
        )
        try:
            self._mixed_default_and_segment_rollback_body(scripts_root, env)
        finally:
            subprocess.run(
                [
                    "flagsmith",
                    "-e",
                    TARGET_KEY,
                    "flag",
                    "update",
                    "fraud_detection",
                    "--disable",
                    "--yes",
                ],
                env=env,
                capture_output=True,
            )

    def _mixed_default_and_segment_rollback_body(self, scripts_root, env):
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
                    "payment_v2",
                    "--sync-segment",
                    "payment_v2:flagsync_empty_all",
                    "--store-root",
                    tmp,
                )
            )
            assert plan.get("operations_bundle") and plan.get("segment_operations_bundle")
            apply_data = _apply_plan(scripts_root, env, plan, tmp)
            assert apply_data.get("ok") is True
            code, rb = _rollback_plan(scripts_root, env, plan, tmp)
            assert rb.get("ok") is True and rb.get("complete") is True, rb
            assert code == 0

    def test_concurrent_segment_change_blocks_rollback(self, flagsmith_env, scripts_root):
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
                    "payment_v2",
                    "--sync-segment",
                    "payment_v2:flagsync_empty_all",
                    "--store-root",
                    tmp,
                )
            )
            _apply_plan(scripts_root, env, plan, tmp)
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
            code, rb = _rollback_plan(scripts_root, env, plan, tmp)
            assert rb.get("ok") is False
            assert rb.get("stale") or rb.get("conflicts")
            assert code != 0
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

    def test_evaluate_succeeds_with_sdk_base(self, flagsmith_env):
        env = dict(flagsmith_env)
        proc = subprocess.run(
            [
                "flagsmith",
                "-e",
                TARGET_KEY,
                "evaluate",
                "payment_v2",
                "--json",
            ],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        data = json.loads(proc.stdout)
        assert "enabled" in data
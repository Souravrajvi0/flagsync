import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _flagsync.apply_ops import validate_approval  # noqa: E402
from _flagsync.preflight_core import assert_environments_distinct  # noqa: E402
from _flagsync.env_resolve import ResolvedEnvironment  # noqa: E402


def test_production_requires_explicit_approval():
    plan = {
        "plan_fingerprint": "abc",
        "destination_environment": "Production",
    }
    with pytest.raises(RuntimeError):
        validate_approval(plan, plan_fingerprint="abc", approve_production=False)


def test_same_environment_rejected():
    envs = [ResolvedEnvironment(1, "Development", "same-key")]
    with pytest.raises(RuntimeError):
        assert_environments_distinct("Development", "Development", envs)
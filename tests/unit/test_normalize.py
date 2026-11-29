import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _flagsync.normalize import (  # noqa: E402
    coerce_bool,
    equivalent_value,
    normalize_environment,
    env_fingerprint,
)
from _flagsync.compare import compare_flags  # noqa: E402
from _flagsync.redact import redact_text  # noqa: E402
from _flagsync.fingerprint import plan_fingerprint  # noqa: E402
from _flagsync.plan_builder import build_plan  # noqa: E402


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_coerce_bool_distinctions():
    assert coerce_bool(False) is False
    assert coerce_bool(0) is False
    assert coerce_bool("") is False
    assert coerce_bool("false") is False
    assert coerce_bool(True) is True
    assert coerce_bool("true") is True
    with pytest.raises(ValueError):
        coerce_bool("maybe")


def test_equivalent_value_types():
    assert equivalent_value(None, None)
    assert not equivalent_value(None, "")
    assert not equivalent_value(False, 0)


def test_normalize_and_fingerprint_stable():
    dev = normalize_environment(load("dev_flags.json"))
    fp1 = env_fingerprint(dev)
    fp2 = env_fingerprint(normalize_environment(load("dev_flags.json")))
    assert fp1 == fp2


def test_selective_diff_and_plan():
    dev = normalize_environment(load("dev_flags.json"))
    stg = normalize_environment(load("staging_flags.json"))
    diffs = compare_flags(dev, stg, features={"checkout_v2", "payment_v2", "discount_rate"})
    kinds = {d.feature for d in diffs}
    assert "checkout_v2" in kinds
    assert "fraud_check" not in kinds
    plan = build_plan(
        instance="test",
        project_id=1,
        project_name="Demo",
        source_env="Development",
        source_key="src",
        dest_env="Staging",
        dest_key="dst",
        source_flags=dev,
        dest_flags=stg,
        diffs=diffs,
        selected_features={"checkout_v2", "payment_v2"},
        exclude={"debug_mode"},
        source_targeting={},
        dest_targeting={},
        targeting_diffs=[],
        sync_segments=[],
        ctx=None,
    )
    assert plan["plan_fingerprint"] == plan_fingerprint(plan)
    features = {b["feature"] for b in plan["operations_bundle"]}
    assert "checkout_v2" in features
    assert "discount_rate" not in features


def test_redact_secrets():
    text = "FLAGSMITH_API_TOKEN=abc123 Authorization: Token secret"
    assert "<redacted>" in redact_text(text) or "redacted" in redact_text(text).lower()


def test_redact_plan_keys():
    from _flagsync.redact import redact_obj

    plan = {
        "_keys": {"source": "ser.abc123", "destination": "ser.xyz789"},
        "operations_bundle": [{"feature": "a", "before": {"enabled": True}}],
    }
    safe = redact_obj(plan)
    assert safe["_keys"]["source"] == "<redacted>"
    assert safe["_keys"]["destination"] == "<redacted>"
"""Unit tests for rollback journal filtering and incomplete status."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _flagsync.rollback_core import rollback_operations_for_plan  # noqa: E402


def test_rollback_only_journaled_applied_ops():
    plan = {
        "operations_bundle": [
            {
                "feature": "a",
                "before": {"enabled": False, "value": None, "value_type": "null"},
            },
            {
                "feature": "b",
                "before": {"enabled": True, "value": None, "value_type": "null"},
            },
        ],
        "segment_operations_bundle": [
            {
                "feature": "payment_v2",
                "segment": "flagsync_empty_all",
                "before": {"feature": "payment_v2", "enabled": True, "segment_name": "flagsync_empty_all"},
            }
        ],
        "apply_journal": {
            "applied": [
                {"feature": "a", "op": "flag_enable"},
                {
                    "feature": "payment_v2",
                    "segment": "flagsync_empty_all",
                    "op": "segment_override_sync",
                },
            ]
        },
    }
    ops = rollback_operations_for_plan(plan)
    features = {o["feature"] for o in ops}
    assert "a" in features
    assert "b" not in features
    assert any(o.get("segment") == "flagsync_empty_all" for o in ops)


def test_new_segment_override_rollback_deletes():
    plan = {
        "segment_operations_bundle": [
            {
                "feature": "payment_v2",
                "segment": "flagsync_empty_all",
                "before": None,
            }
        ],
    }
    ops = rollback_operations_for_plan(plan)
    assert len(ops) == 1
    assert ops[0]["op"] == "segment_override_delete"
    assert "delete" in ops[0]["cli"]


def test_empty_journal_applied_yields_no_restore_ops():
    plan = {
        "operations_bundle": [{"feature": "a", "before": {"enabled": True}}],
        "apply_journal": {"applied": []},
    }
    assert rollback_operations_for_plan(plan) == []


def test_rollback_clears_value_when_journal_set_value_and_before_was_empty():
    plan = {
        "operations_bundle": [
            {
                "feature": "banner",
                "before": {"enabled": True, "value": None, "value_type": "null"},
                "after": {"enabled": True, "value": "promoted", "value_type": "string"},
            }
        ],
        "apply_journal": {"applied": [{"feature": "banner", "op": "flag_set_value"}]},
    }
    ops = rollback_operations_for_plan(plan)
    clear_ops = [o for o in ops if o.get("op") == "default_value_clear"]
    assert len(clear_ops) == 1
    assert clear_ops[0]["cli"] == ["flag", "update", "banner", "--value", ""]
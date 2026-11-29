"""Segment sync idempotency skip in plan_builder."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _flagsync.normalize import NormalizedFlag  # noqa: E402
from _flagsync.plan_builder import build_plan  # noqa: E402
from _flagsync.targeting import NormalizedOverride  # noqa: E402


def _flag(name: str, enabled: bool) -> NormalizedFlag:
    return NormalizedFlag(
        name=name,
        enabled=enabled,
        value=None,
        value_type="null",
        feature_type="standard",
        segment_override_count=1,
        identity_override_count=0,
    )


def test_identical_segment_override_is_skipped_not_promoted():
    o = NormalizedOverride(
        kind="segment",
        feature="payment_v2",
        segment_name="flagsync_empty_all",
        segment_id=139,
        identifier=None,
        priority=0,
        enabled=True,
        value=None,
        value_type="null",
    )
    flags = {"payment_v2": _flag("payment_v2", True)}
    plan = build_plan(
        instance="test",
        project_id=1,
        project_name="p",
        source_env="s",
        source_key="sk",
        dest_env="t",
        dest_key="dk",
        source_flags=flags,
        dest_flags=flags,
        diffs=[],
        selected_features={"payment_v2"},
        exclude=set(),
        source_targeting={"payment_v2": [o]},
        dest_targeting={"payment_v2": [o]},
        targeting_diffs=[],
        sync_segments=[("payment_v2", "flagsync_empty_all")],
        ctx=None,
    )
    assert plan["segment_operations_bundle"] == []
    assert "payment_v2:segment:flagsync_empty_all" in plan["skipped"]
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "flagsync" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _flagsync.targeting import (  # noqa: E402
    NormalizedOverride,
    compare_targeting,
    targeting_fingerprint,
)


def _seg(feature: str, name: str, enabled: bool) -> NormalizedOverride:
    return NormalizedOverride(
        kind="segment",
        feature=feature,
        segment_name=name,
        segment_id=1,
        identifier=None,
        priority=0,
        enabled=enabled,
        value=None,
        value_type="null",
    )


def test_same_count_different_content_fingerprint():
    a = [_seg("payment_v2", "premium", True)]
    b = [_seg("payment_v2", "premium", False)]
    assert len(a) == len(b) == 1
    assert targeting_fingerprint(a) != targeting_fingerprint(b)
    diffs = compare_targeting("payment_v2", a, b)
    assert diffs and diffs[0]["kind"] == "segment_override_diff"
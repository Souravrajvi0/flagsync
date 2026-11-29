"""Classify configuration differences between normalized environments."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from .normalize import NormalizedFlag, equivalent_value


class DiffKind(str, Enum):
    IDENTICAL = "identical"
    ENABLED_STATE = "enabled_state"
    REMOTE_VALUE = "remote_value"
    MISSING_IN_SOURCE = "missing_in_source"
    MISSING_IN_DESTINATION = "missing_in_destination"
    TARGETING = "targeting"
    VARIANT = "variant"
    PRIORITY = "priority"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class FlagDiff:
    feature: str
    kind: DiffKind
    source: dict[str, Any] | None
    destination: dict[str, Any] | None
    detail: str


def compare_flags(
    source: dict[str, NormalizedFlag],
    destination: dict[str, NormalizedFlag],
    *,
    features: set[str] | None = None,
) -> list[FlagDiff]:
    names = set(source) | set(destination)
    if features:
        names &= features
    diffs: list[FlagDiff] = []
    for name in sorted(names):
        s = source.get(name)
        d = destination.get(name)
        if s is None and d is not None:
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.MISSING_IN_SOURCE,
                    None,
                    d.to_dict(),
                    "Feature exists only in destination",
                )
            )
            continue
        if d is None and s is not None:
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.MISSING_IN_DESTINATION,
                    s.to_dict(),
                    None,
                    "Feature exists only in source",
                )
            )
            continue
        assert s and d
        if s.enabled != d.enabled:
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.ENABLED_STATE,
                    s.to_dict(),
                    d.to_dict(),
                    f"enabled {d.enabled} -> {s.enabled}",
                )
            )
        if not equivalent_value(s.value, d.value):
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.REMOTE_VALUE,
                    s.to_dict(),
                    d.to_dict(),
                    "default remote value differs",
                )
            )
        if s.segment_override_count != d.segment_override_count:
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.TARGETING,
                    s.to_dict(),
                    d.to_dict(),
                    "segment override count differs (content not compared in MVP)",
                )
            )
        if s.feature_type != d.feature_type:
            diffs.append(
                FlagDiff(
                    name,
                    DiffKind.VARIANT,
                    s.to_dict(),
                    d.to_dict(),
                    "feature type differs (multivariate sync not in MVP)",
                )
            )
        if not any(
            diff.feature == name and diff.kind != DiffKind.IDENTICAL for diff in diffs[-3:]
        ):
            pass
    # Mark identical explicitly only when requested — skip to save tokens
    return diffs


def filter_features_by_patterns(all_names: set[str], patterns: list[str]) -> set[str]:
    if not patterns:
        return set()
    out: set[str] = set()
    for name in all_names:
        lower = name.lower()
        for pat in patterns:
            if pat.startswith("/") and pat.endswith("/") and len(pat) > 2:
                import re

                if re.search(pat[1:-1], name):
                    out.add(name)
            elif pat in lower or lower.startswith(pat.lower()):
                out.add(name)
    return out


def compact_report(diffs: list[FlagDiff]) -> str:
    lines = [f"{len(diffs)} difference(s)"]
    for d in diffs[:200]:
        lines.append(f"- {d.feature}: {d.kind.value} — {d.detail}")
    if len(diffs) > 200:
        lines.append(f"... and {len(diffs) - 200} more")
    return "\n".join(lines)
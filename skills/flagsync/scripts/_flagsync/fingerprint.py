"""Stable fingerprints for plans and environment state."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint_env(flags: dict[str, Any]) -> str:
    return sha256_hex(canonical_json(flags))


def plan_fingerprint(plan: dict[str, Any]) -> str:
    payload = {
        "plan_id": plan.get("plan_id"),
        "source": plan.get("source_environment"),
        "destination": plan.get("destination_environment"),
        "operations": plan.get("operations_bundle"),
        "segment_operations": plan.get("segment_operations_bundle"),
        "destination_fingerprint_at_plan": plan.get("destination_fingerprint_at_plan"),
        "destination_combined_fingerprint_at_plan": plan.get(
            "destination_combined_fingerprint_at_plan"
        ),
    }
    return sha256_hex(canonical_json(payload))
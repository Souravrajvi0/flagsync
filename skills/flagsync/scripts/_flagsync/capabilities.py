"""Capability matrix for FlagSync (CLI-native vs passthrough vs unsupported)."""

from __future__ import annotations

CAPABILITIES = {
    "environment_list": {"support": "native", "cli": ["environment", "list"]},
    "environment_document": {"support": "native", "cli": ["environment", "document"]},
    "flag_list": {"support": "native", "cli": ["flag", "list"]},
    "flag_get": {"support": "native", "cli": ["flag", "get"]},
    "flag_enable_disable": {"support": "native", "cli": ["flag", "update", "--enable|--disable"]},
    "flag_scalar_value": {"support": "native", "cli": ["flag", "update", "--value"]},
    "flag_segment_override_list": {"support": "native", "cli": ["flag", "list", "--feature"]},
    "flag_segment_override_update": {"support": "native", "cli": ["flag", "update", "--segment"]},
    "flag_multivariate_weights": {"support": "native", "cli": ["flag", "update", "--weight"]},
    "feature_list": {"support": "native", "cli": ["feature", "list"]},
    "evaluate_identity": {"support": "native", "cli": ["evaluate"]},
    "segment_override_env_sync": {
        "support": "native",
        "cli": ["flag", "update", "--segment"],
        "note": "Environment-level override state only; segment rule trees are not modified",
    },
    "segment_rule_project_sync": {
        "support": "unsupported",
        "reason": "Requires explicit project-wide segment update (#5231); blocked by default",
    },
    "cross_instance_migration": {"support": "unsupported", "reason": "Out of MVP scope"},
    "feature_dependencies": {"support": "read_only", "cli": ["api", "GET", "features/.../dependencies/"]},
    "environment_clone_all": {"support": "native", "cli": ["environment", "clone"], "note": "Full clone; not selective promotion"},
    "terraform_state": {"support": "external", "note": "HashiCorp provider; not orchestrated by FlagSync"},
}

PRODUCTION_NAME_HINTS = frozenset({"production", "prod", "live", "release"})
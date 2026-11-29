"""Fetch and normalize environment configuration."""

from __future__ import annotations

from typing import Any

from .cli import CLIContext, run_json
from .normalize import NormalizedFlag, normalize_environment


def fetch_flags(ctx: CLIContext, environment_key: str) -> list[dict[str, Any]]:
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=environment_key,
        config_path=ctx.config_path,
    )
    data = run_json(["flag", "list"], ctx=sub)
    if not data:
        return []
    if not isinstance(data, list):
        raise RuntimeError("Unexpected flag list payload")
    return data


def discover_environment(
    ctx: CLIContext,
    environment_key: str,
) -> dict[str, NormalizedFlag]:
    raw = fetch_flags(ctx, environment_key)
    return normalize_environment(raw)


def fetch_flag_detail(ctx: CLIContext, environment_key: str, feature: str) -> dict[str, Any]:
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=environment_key,
        config_path=ctx.config_path,
    )
    return run_json(["flag", "get", feature], ctx=sub) or {}


def segment_overrides_for_feature(
    ctx: CLIContext, environment_key: str, feature: str
) -> list[dict[str, Any]]:
    sub = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=environment_key,
        config_path=ctx.config_path,
    )
    data = run_json(["flag", "list", "--feature", feature], ctx=sub)
    if not data:
        return []
    if isinstance(data, list):
        return data
    return [data]
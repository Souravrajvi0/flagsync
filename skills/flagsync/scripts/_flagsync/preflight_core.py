"""Preflight validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .capabilities import CAPABILITIES
from .cli import CLIContext, cli_version, ensure_min_version, run_flagsmith, run_json
from .env_resolve import (
    ResolvedContext,
    ResolvedEnvironment,
    instance_label,
    list_environments,
    resolve_environment_name,
    resolve_project,
)


@dataclass
class PreflightReport:
    ok: bool
    cli_version: str
    instance: str
    api_url: str
    auth: dict[str, Any]
    project: ResolvedContext | None = None
    environments: list[ResolvedEnvironment] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "cli_version": self.cli_version,
            "instance": self.instance,
            "api_url": self.api_url,
            "auth": self.auth,
            "project": {
                "id": self.project.project_id,
                "name": self.project.project_name,
                "organisation_id": self.project.organisation_id,
                "organisation_name": self.project.organisation_name,
            }
            if self.project
            else None,
            "environments": [{"id": e.id, "name": e.name} for e in self.environments],
            "capabilities_native": [k for k, v in CAPABILITIES.items() if v["support"] == "native"],
            "errors": self.errors,
            "warnings": self.warnings,
        }


def run_preflight(ctx: CLIContext) -> PreflightReport:
    report = PreflightReport(ok=False, cli_version="unknown", instance="", api_url="", auth={})
    try:
        ensure_min_version("2.0.0")
        report.cli_version = cli_version()
    except Exception as exc:  # noqa: BLE001
        report.errors.append(str(exc))
        return report
    if not ctx.api_url:
        report.errors.append("FLAGSMITH_API_URL is required for self-hosted; unset risks Cloud default")
        return report
    base = ctx.api_url.rstrip("/")
    if base.endswith("/api/v1"):
        report.warnings.append(
            "FLAGSMITH_API_URL should be the API host root (no /api/v1) to avoid HTML responses"
        )
        base = base[: -len("/api/v1")]
    ctx = CLIContext(
        api_url=base,
        sdk_api_url=ctx.sdk_api_url,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=ctx.environment_key,
        config_path=ctx.config_path,
    )
    report.api_url = base
    report.instance = instance_label(base)
    try:
        proc = run_flagsmith(["auth", "status", "--json"], ctx=ctx)
        import json

        report.auth = json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {"raw": proc.stdout.strip()}
    except Exception as exc:  # noqa: BLE001
        report.errors.append(f"Authentication failed: {exc}")
        report.warnings.append(
            "Use `flagsmith login` on a workstation with a keychain, or set FLAGSMITH_API_KEY_<host> for Master API keys"
        )
        return report
    try:
        report.project = resolve_project(ctx)
        report.environments = list_environments(ctx, report.project.project_id)
    except Exception as exc:  # noqa: BLE001
        report.errors.append(str(exc))
        return report
    report.ok = True
    return report


def assert_environments_distinct(
    source_name: str, dest_name: str, envs: list[ResolvedEnvironment]
) -> tuple[ResolvedEnvironment, ResolvedEnvironment]:
    src = resolve_environment_name(source_name, envs)
    dst = resolve_environment_name(dest_name, envs)
    if src.api_key == dst.api_key or src.id == dst.id:
        raise RuntimeError("Source and destination environments must differ")
    return src, dst
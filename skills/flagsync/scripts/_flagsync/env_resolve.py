"""Resolve organisations, projects, and environments via the CLI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from .cli import CLIContext, run_json


@dataclass(frozen=True)
class ResolvedEnvironment:
    id: int
    name: str
    api_key: str


@dataclass(frozen=True)
class ResolvedContext:
    api_url: str
    sdk_api_url: str
    project_id: int
    project_name: str
    organisation_id: int | None
    organisation_name: str | None


def _norm(s: str) -> str:
    return s.strip().casefold()


def parse_instance_urls(api_url: str) -> tuple[str, str]:
    base = api_url.rstrip("/")
    if base.endswith("/api/v1"):
        base = base[: -len("/api/v1")]
    sdk = f"{base}/api/v1/"
    return base, sdk


def resolve_project(ctx: CLIContext) -> ResolvedContext:
    base, sdk = parse_instance_urls(ctx.api_url if ctx.api_url else "https://api.flagsmith.com")
    bare = CLIContext(
        api_url=base,
        sdk_api_url=sdk,
        project=ctx.project,
        organisation=ctx.organisation,
        environment_key=None,
        config_path=ctx.config_path,
    )
    projects = run_json(["project", "list"], ctx=bare) or []
    if not projects:
        raise RuntimeError("No projects visible for the current credentials")
    if ctx.project:
        needle = ctx.project.strip()
        matches = [
            p
            for p in projects
            if needle == str(p.get("id")) or _norm(needle) == _norm(str(p.get("name", "")))
        ]
        if len(matches) != 1:
            names = ", ".join(f"{p.get('id')}:{p.get('name')}" for p in projects)
            raise RuntimeError(f"Project {needle!r} is ambiguous or missing. Visible: {names}")
        project = matches[0]
    else:
        if len(projects) != 1:
            names = ", ".join(f"{p.get('id')}:{p.get('name')}" for p in projects)
            raise RuntimeError(f"Multiple projects found; set --project or FLAGSMITH_PROJECT. Visible: {names}")
        project = projects[0]
    org = project.get("organisation")
    org_id = None
    org_name = None
    if isinstance(org, dict):
        org_id = org.get("id")
        org_name = org.get("name")
    elif isinstance(org, int):
        org_id = org
    return ResolvedContext(
        api_url=base,
        sdk_api_url=sdk,
        project_id=int(project["id"]),
        project_name=str(project.get("name", "")),
        organisation_id=org_id,
        organisation_name=org_name,
    )


def list_environments(ctx: CLIContext, project_id: int) -> list[ResolvedEnvironment]:
    bare = CLIContext(
        api_url=ctx.api_url,
        sdk_api_url=ctx.sdk_api_url,
        project=str(project_id),
        organisation=ctx.organisation,
        environment_key=None,
        config_path=ctx.config_path,
    )
    rows = run_json(["environment", "list"], ctx=bare) or []
    out: list[ResolvedEnvironment] = []
    for row in rows:
        out.append(
            ResolvedEnvironment(
                id=int(row["id"]),
                name=str(row["name"]),
                api_key=str(row.get("api_key") or row.get("key") or ""),
            )
        )
    return out


def resolve_environment_name(name: str, envs: list[ResolvedEnvironment]) -> ResolvedEnvironment:
    if not name.strip():
        raise RuntimeError("Environment name is required")
    needle = _norm(name)
    matches = [e for e in envs if _norm(e.name) == needle]
    if not matches:
        # allow sdk key lookup
        matches = [e for e in envs if e.api_key == name.strip()]
    if not matches:
        avail = ", ".join(e.name for e in envs)
        raise RuntimeError(f"Environment {name!r} not found. Available: {avail}")
    if len(matches) > 1:
        raise RuntimeError(f"Environment {name!r} is ambiguous")
    return matches[0]


def is_productionish(name: str) -> bool:
    n = _norm(name)
    from .capabilities import PRODUCTION_NAME_HINTS

    return any(h in n for h in PRODUCTION_NAME_HINTS)


def instance_label(api_url: str) -> str:
    host = urlparse(api_url).netloc or api_url
    if host.startswith("api.") or host == "api.flagsmith.com":
        return "flagsmith-cloud"
    return host
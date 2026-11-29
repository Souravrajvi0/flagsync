"""Invoke the official Flagsmith CLI (@flagsmith/cli v2+)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

from .redact import redact_text


class FlagsmithCLIError(RuntimeError):
  def __init__(self, message: str, *, cmd: list[str], stderr: str = "") -> None:
      super().__init__(message)
      self.cmd = cmd
      self.stderr = stderr


@dataclass(frozen=True)
class CLIContext:
    api_url: str
    sdk_api_url: str | None
    project: str | None
    organisation: str | None
    environment_key: str | None
    config_path: str | None
    no_input: bool = True


def resolve_binary() -> str:
    path = shutil.which("flagsmith")
    if path:
        return path
    raise FlagsmithCLIError(
        "flagsmith CLI not found in PATH. Install @flagsmith/cli (npm i -g @flagsmith/cli).",
        cmd=["flagsmith"],
    )


def instance_api_key_env(api_url: str) -> str | None:
    """Env var name the CLI uses for Master API keys on headless hosts."""
    host = urlparse(api_url).netloc or api_url
    host = host.replace(".", "_").replace(":", "_").replace("-", "_")
    return f"FLAGSMITH_API_KEY_{host}"


def build_cli_env(base: Mapping[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    if base:
        env.update(base)
    api_url = env.get("FLAGSMITH_API_URL", "https://api.flagsmith.com").rstrip("/")
    if api_url.endswith("/api/v1"):
        api_url = api_url[: -len("/api/v1")]
    env["FLAGSMITH_API_URL"] = api_url
    key_env = instance_api_key_env(api_url)
    if key_env and key_env not in env:
        # Accept generic master key variables without echoing values.
        for generic in (
            "FLAGSMITH_MASTER_API_KEY",
            "FLAGSMITH_MASTER_KEY",
            "FLAGSMITH_ADMIN_API_KEY",
        ):
            if generic in env:
                env[key_env] = env[generic]
                break
    return env


def run_flagsmith(
    args: Sequence[str],
    *,
    ctx: CLIContext | None = None,
    extra_env: Mapping[str, str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    binary = resolve_binary()
    cmd = [binary, *args]
    env = build_cli_env(extra_env)
    if ctx:
        if ctx.api_url:
            env["FLAGSMITH_API_URL"] = ctx.api_url.rstrip("/")
        if ctx.sdk_api_url:
            env["FLAGSMITH_SDK_API_URL"] = ctx.sdk_api_url
        if ctx.project:
            env["FLAGSMITH_PROJECT"] = ctx.project
        if ctx.organisation:
            env["FLAGSMITH_ORGANISATION"] = ctx.organisation
        if ctx.environment_key:
            env["FLAGSMITH_ENVIRONMENT"] = ctx.environment_key
        if ctx.config_path:
            env["FLAGSMITH_CONFIG_PATH"] = ctx.config_path
        if ctx.no_input:
            env["FLAGSMITH_NO_INPUT"] = "1"
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
        check=False,
    )
    combined = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0 or combined.lstrip().startswith("Error:") or "\nError:" in combined:
        raise FlagsmithCLIError(
            redact_text(proc.stderr.strip() or proc.stdout.strip() or "flagsmith failed"),
            cmd=cmd,
            stderr=redact_text(proc.stderr),
        )
    return proc


def run_json(
    args: Sequence[str],
    *,
    ctx: CLIContext | None = None,
    extra_env: Mapping[str, str] | None = None,
    jq: str | None = None,
) -> Any:
    json_args = list(args) + ["--json"]
    if jq:
        json_args += ["--jq", jq]
    proc = run_flagsmith(json_args, ctx=ctx, extra_env=extra_env)
    raw = proc.stdout.strip()
    if not raw:
        return None
    return json.loads(raw)


def cli_version() -> str:
    proc = run_flagsmith(["-v"])
    m = re.search(r"v?(\d+\.\d+\.\d+)", proc.stdout + proc.stderr)
    if not m:
        return proc.stdout.strip() or "unknown"
    return m.group(1)


def ensure_min_version(min_version: str = "2.0.0") -> None:
    current = cli_version()
    if _version_tuple(current) < _version_tuple(min_version):
        raise FlagsmithCLIError(
            f"flagsmith CLI {current} is too old; need >={min_version} (@flagsmith/cli).",
            cmd=["flagsmith", "-v"],
        )


def _version_tuple(v: str) -> tuple[int, ...]:
    parts: list[int] = []
    for piece in v.split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            break
    return tuple(parts)
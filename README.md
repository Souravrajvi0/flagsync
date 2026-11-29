# FlagSync

Safely compare, promote, verify, and roll back **Flagsmith** feature configuration between environments using an [Agent Skill](https://agentskills.io/specification) and [**@flagsmith/cli**](https://flagsmith.github.io/flagsmith-cli/) v2.

## Install

```bash
GIT_CONFIG_GLOBAL=/dev/null npx skills add https://github.com/Souravrajvi0/flagsync.git#main -y
# or: bash install-skill.sh main
```

```bash
npm i -g @flagsmith/cli@2
```

Skill path after install: `.agents/skills/flagsync/` — run `python scripts/flagsync.py <command> …` from that directory.

Git hook / `git-lfs` install issues: [docs/INSTALL.md](docs/INSTALL.md).

## What it does

`Discover → Compare → Plan → Approve → Apply → Verify → Rollback`

- Selective boolean/scalar defaults and optional **environment-level** segment override sync (`--sync-segment`)
- Targeting fingerprints and stale-plan detection
- Verified rollback with apply journal and conflict guard
- Human approval required before mutations (`--approval-token approved`)

**Demo:** https://youtu.be/RJ7rkMkGms0

## Example prompts

| You say | Agent runs |
|---------|------------|
| Compare Source and Target for payment flags | `compare --match payment` |
| Promote one segment override; preserve the rest | `plan --sync-segment payment_v2:flagsync_empty_all` → show plan → wait for approval |
| Verify or rollback | `verify` / `rollback` with matching fingerprint + approval |

## Documentation

| Topic | Doc |
|-------|-----|
| Architecture | [docs/architecture.md](docs/architecture.md) |
| Capabilities | [docs/capability-matrix.md](docs/capability-matrix.md) |
| Safety & secrets | [docs/safety-model.md](docs/safety-model.md) |
| CLI compatibility | [docs/compatibility.md](docs/compatibility.md) |
| Validation & benchmarks | [docs/validation.md](docs/validation.md) |
| Sandbox example | [examples/commercelab/DEMO.md](examples/commercelab/DEMO.md) |

## Tests

```bash
pytest tests/unit -q          # CI default
pytest tests/ -q              # includes live integration when configured
```

See [docs/validation.md](docs/validation.md) for recorded results and payload benchmarks.

## Self-hosted auth

```bash
export FLAGSMITH_API_URL=http://127.0.0.1:8000
export FLAGSMITH_API_KEY_<host>=<master-api-key>
export FLAGSMITH_PROJECT=<project-id>
```

Use the host-root SDK URL for `flagsmith evaluate` on self-hosted (`FLAGSMITH_SDK_API_URL`, not `/api/v1/`). Details: [docs/safety-model.md](docs/safety-model.md).

## Limitations

Multivariate weights, identity override writes, project-wide segment rule mutation, cross-instance migration, and creating missing features in destination are out of scope — see [docs/capability-matrix.md](docs/capability-matrix.md).

MIT — [LICENSE](LICENSE)
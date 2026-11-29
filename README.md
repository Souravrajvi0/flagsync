# FlagSync

**Safely synchronize Flagsmith feature configurations between environments** using an installable [Agent Skill](https://agentskills.io/specification) and the official [**@flagsmith/cli**](https://flagsmith.github.io/flagsmith-cli/) (v2).

Built for **WeMakeDevs Toggle Wars — Track 4**.

## Problem

Developers have asked for environment sync since [#542 (2021)](https://github.com/Flagsmith/flagsmith/issues/542). Segment overrides ([#1472](https://github.com/Flagsmith/flagsmith/issues/1472), [#5231](https://github.com/Flagsmith/flagsmith/issues/5231)), diffable exports ([#6303](https://github.com/Flagsmith/flagsmith/issues/6303)), and per-feature migration ([#7072](https://github.com/Flagsmith/flagsmith/issues/7072)) remain painful. Full clones and destructive imports are risky ([#7166](https://github.com/Flagsmith/flagsmith/issues/7166)).

## What FlagSync does

```
Discover → Compare → Plan → Approve → Apply → Verify → Rollback
```

- **Selective** promotion (features / substring groups)  
- **Preserves** segment & identity overrides by default (content fingerprints, not counts only)  
- **Selective segment override sync** via `--sync-segment feature:segment_name` (environment-level; rules unchanged)  
- **Dry-run** plans with deterministic fingerprints  
- **Stale-state** guard before apply  
- **Rollback** from pre-apply snapshots  

Not a replacement CLI, MCP server, or dashboard.

## Install

```bash
npx skills add Souravrajvi0/flagsync
```

If install fails on hosts without Git LFS, clone the repo and point your agent at `skills/flagsync/` directly.

Requires global CLI:

```bash
npm i -g @flagsmith/cli@2
```

## Authentication

On a workstation: `flagsmith login`.

On headless workers:

```bash
export FLAGSMITH_API_URL=http://127.0.0.1:8000        # host root, not /api/v1
export FLAGSMITH_API_KEY_127_0_0_1_8000=<master-api-key>
export FLAGSMITH_PROJECT=1
```

Never paste admin tokens into agent chat. See `docs/compatibility.md`.

## Example prompts

- “Compare FlagSync Source and FlagSync Target for checkout-related flags.”  
- “Promote payment flags to Target; preserve Target-specific targeting; sync the premium segment override.”  
- “Apply plan `<id>` after I approve fingerprint `<hash>`.”  
- “Rollback my last FlagSync promotion.”

## Scripts (deterministic)

Agent driver: `python skills/flagsync/scripts/flagsync.py <compare|plan|apply|verify|rollback> …`

```bash
python skills/flagsync/scripts/preflight.py --json
python skills/flagsync/scripts/compare.py --source Development --destination Production --match checkout --json
python skills/flagsync/scripts/plan.py --source Development --destination Production --match payment --json
python skills/flagsync/scripts/apply.py --plan-id … --plan-fingerprint … --approval-token approved
python skills/flagsync/scripts/verify.py --plan-id … --json
python skills/flagsync/scripts/rollback.py --plan-id … --plan-fingerprint … --approval-token approved
```

## vs alternatives

| Approach | Selective | Approval / dry-run | Agent-native | Preserves targeting |
|----------|-----------|-------------------|--------------|---------------------|
| Environment clone | No | No | No | No |
| Import/export | Partial | Risky | No | No |
| Manual CLI | Yes | Manual | No | Manual |
| Terraform | Yes | PR-based | No | Depends |
| **FlagSync** | Yes | Built-in | Yes | Default preserve |

## Tests

```bash
pytest tests/unit -q
# Live instance (this VM):
pytest tests/integration -m integration -q
```

**Results (2026-11-29 Phase 2):** **15 passed** (8 unit + 7 live integration on `FlagSync Source`/`FlagSync Target`). See `benchmarks/results-2026-11-29.txt`.

## Docs

- [Research](docs/research.md) · [Architecture](docs/architecture.md) · [Safety](docs/safety-model.md) · [Benchmarks](benchmarks/README.md)  
- [CommerceLab demo](examples/commercelab/DEMO.md)

## Roadmap

| Priority | Item |
|----------|------|
| P0 | ✅ Core workflow |
| P1 | ✅ Env-level segment override sync (`--sync-segment`); project rule trees still read-only |
| P1 | Multivariate allocations |
| P2 | Git drift detection |

## License

MIT — see [LICENSE](LICENSE).
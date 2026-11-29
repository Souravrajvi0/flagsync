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
- **Preserves** segment & identity overrides by default  
- **Dry-run** plans with deterministic fingerprints  
- **Stale-state** guard before apply  
- **Rollback** from pre-apply snapshots  

Not a replacement CLI, MCP server, or dashboard.

## Install

```bash
npx skills add Souravrajvi0/flagsync
```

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

- “Compare Development and Production for checkout-related flags.”  
- “Plan promotion of `payment_v2` to Production; exclude `debug_mode`; show preserved targeting.”  
- “Apply plan `<id>` after I approve fingerprint `<hash>`.”  
- “Rollback my last FlagSync promotion.”

## Scripts (deterministic)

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

**Results (2026-11-29):** 7 unit + 2 integration passed; CommerceLab `test1` apply/verify/rollback rehearsed.

## Docs

- [Research](docs/research.md) · [Architecture](docs/architecture.md) · [Safety](docs/safety-model.md) · [Benchmarks](benchmarks/README.md)  
- [CommerceLab demo](examples/commercelab/DEMO.md)

## Roadmap

| Priority | Item |
|----------|------|
| P0 | ✅ Core workflow (this release) |
| P1 | Segment override sync by segment identity |
| P1 | Multivariate allocations |
| P2 | Git drift detection |

## License

MIT — see [LICENSE](LICENSE).
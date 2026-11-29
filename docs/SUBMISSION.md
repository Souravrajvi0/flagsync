# Hackathon submission — Track 4 FlagSync

**Title:** FlagSync — safe environment synchronization Agent Skill  
**Track:** WeMakeDevs Toggle Wars · Track 4  
**Repo:** `Souravrajvi0/flagsync`  
**CLI:** `@flagsmith/cli` v2.0.0  

## Judging criteria

1. **End-to-end workflow** — Discover → Compare → Plan → Approve → Apply → Verify → Rollback implemented with real CLI against CommerceLab self-hosted Flagsmith (`examples/commercelab/DEMO.md`).  
2. **Token efficiency** — Compact JSON scripts + selective diffs; see `benchmarks/README.md` (estimated; method documented).  
3. **Creative CLI usage** — `flag list`, `flag update`, `auth status`, planned `api` passthrough for dependencies; jq-friendly `--json` outputs.  
4. **Production safety** — Fingerprints, production approval flag, no agent `--yes` until human approval, stale detection, rollback snapshots, secret redaction.

## Evidence

- Unit tests: normalization, plan hash, approval guards  
- Integration tests: read-only compare; apply rejection without approval  
- Live rehearsal: `test1` Development→Production apply, verify, rollback (2026-11-29)

## Install

```bash
npx skills add Souravrajvi0/flagsync
npm i -g @flagsmith/cli@2
```
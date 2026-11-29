# FlagSync research

## Developer pain

Environment-level synchronization has been requested repeatedly since 2021. Teams run Dev → Staging → Prod pipelines but Flagsmith still lacks a **selective**, **reviewable** promotion path for defaults **and** targeting.

| Issue | Status (verified 2026-11-29) | Pain |
|-------|------------------------------|------|
| [#542](https://github.com/Flagsmith/flagsmith/issues/542) | Open | Apply feature state, MV, segment overrides across environments |
| [#1472](https://github.com/Flagsmith/flagsmith/issues/1472) | Open | Sync segment overrides to all environments |
| [#5231](https://github.com/Flagsmith/flagsmith/issues/5231) | Open | Sync segment **rules** across environments |
| [#7072](https://github.com/Flagsmith/flagsmith/issues/7072) | Open | Per-feature JSON export/import in UI |
| [#6303](https://github.com/Flagsmith/flagsmith/issues/6303) | Open | Diffable exports / CLI ergonomics for nested JSON |
| [#4461](https://github.com/Flagsmith/flagsmith/issues/4461) | Open | Declarative / operator-style configuration (related GitOps need) |
| [#7166](https://github.com/Flagsmith/flagsmith/issues/7166) | Closed (PR #7349) | Destructive import affected non-target environments — safety caution |
| [Discussion #3983](https://github.com/Flagsmith/flagsmith/discussions/3983) | Open | GitOps workflow expectations |

Common themes: **manual repetition**, **error-prone segment copying**, **poor diff ergonomics**, **unsafe bulk import/clone**.

## Existing Flagsmith capabilities

| Capability | Mechanism | Limitation for selective sync |
|------------|-----------|-------------------------------|
| Environment clone | `flagsmith environment clone` | Copies entire environment, not selective |
| Import/export | Dashboard / API tasks | Broad or destructive; #7166 showed cross-env risk |
| Terraform provider | HashiCorp | PR-heavy; not agent-native dry-run |
| CLI v2 (`@flagsmith/cli`) | `flag list/get/update`, `api` passthrough | No built-in diff/plan/approval workflow |
| Identity evaluation | `flagsmith evaluate` | Verifies SDK view, not admin promotion intent |

## What FlagSync adds

An **Agent Skill** wrapping CLI v2 with:

1. Normalized diff taxonomy  
2. Immutable plan + fingerprint  
3. Human approval boundary (local; not a second auth system)  
4. Stale-state detection  
5. Rollback snapshot  
6. Token-efficient JSON + scripts (not full environment dumps in chat)

## CLI vs API passthrough (MVP)

| Operation | Path |
|-----------|------|
| List flags / get flag | Native `flag list`, `flag get` |
| Enable/disable, scalar value | Native `flag update` (+ `--yes` only after plan approval) |
| Segment override content | Read via `flag list --feature`; write P1 |
| Dependencies | Read via `flagsmith api …/dependencies/` when needed |
| Create missing features | Unsupported in MVP (report `missing_in_destination`) |

## Unsupported / P1 / P2

- **P1:** Segment override sync by semantic segment identity (#1472, #5231)  
- **P1:** Multivariate weights  
- **P1:** Dependency-aware ordering  
- **P2:** Git-based drift  
- **P2:** Cross-instance migration  

## Why a skill, not another platform

Competes with neither Terraform nor the dashboard. It meets developers in the **coding agent** they already use, keeps **deterministic** logic in Python, and centres the official CLI instead of reimplementing it.
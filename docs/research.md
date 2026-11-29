# Problem background

Flagsmith teams often promote configuration Dev → Staging → Prod without a **selective**, **reviewable** path for defaults and environment-level targeting. Common pain: manual repetition, unsafe bulk import/clone, and weak diff ergonomics.

## Related Flagsmith discussions

| Issue / discussion | Status (2026-11) | Theme |
|--------------------|------------------|--------|
| [#542](https://github.com/Flagsmith/flagsmith/issues/542) | Open | Sync feature state and overrides across environments |
| [#1472](https://github.com/Flagsmith/flagsmith/issues/1472) | Open | Segment overrides across environments |
| [#5231](https://github.com/Flagsmith/flagsmith/issues/5231) | Open | Segment **rules** sync |
| [#7072](https://github.com/Flagsmith/flagsmith/issues/7072) | Open | Per-feature export/import |
| [#6303](https://github.com/Flagsmith/flagsmith/issues/6303) | Open | Diffable / CLI-friendly nested config |
| [#4461](https://github.com/Flagsmith/flagsmith/issues/4461) | Open | Declarative / GitOps-style configuration |
| [#7166](https://github.com/Flagsmith/flagsmith/issues/7166) | Closed | Import safety across environments |
| [Discussion #3983](https://github.com/Flagsmith/flagsmith/discussions/3983) | Open | GitOps workflow expectations |

## Existing tools vs FlagSync

| Approach | Limitation for selective sync |
|----------|------------------------------|
| `environment clone` | Whole environment, not selective |
| Dashboard import/export | Broad or destructive operations |
| Terraform provider | PR-centric, not agent-native dry-run |
| `@flagsmith/cli` v2 | No built-in diff → plan → approve → verify → rollback |

FlagSync is an **Agent Skill** on top of CLI v2: normalized diffs, immutable plans with fingerprints, human approval boundary, stale detection, verified rollback, and compact JSON for agents.

Detailed capabilities: [capability-matrix.md](capability-matrix.md).
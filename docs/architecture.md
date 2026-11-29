# Architecture

```text
User intent (natural language)
        │
        ▼
   Agent + SKILL.md
        │
        ├── read-only scripts ──► @flagsmith/cli ──► Admin / SDK API
        │
        └── apply/rollback (approved) ──► flag update + --yes
```

## Components

| Layer | Responsibility |
|-------|----------------|
| `SKILL.md` | Workflow, safety rules, when to load references |
| `scripts/_flagsync/*` | Normalization, diff, plan hash, CLI wrapper, redaction |
| `scripts/*.py` | CLI entrypoints (`--json` for agents) |
| `~/.flagsync/plans/` | Immutable plans, rollback snapshots (local, 0600) |

## Data flow

1. **Preflight** resolves API host, auth, project, environments (rejects self→self).  
2. **Discover** pulls `flag list --json` per environment key.  
3. **Compare** classifies diffs; never writes.  
4. **Plan** builds `operations_bundle`, `preserved`, `destination_fingerprint_at_plan`.  
5. **Apply** checks fingerprint + approval; optional `--approve-production`; appends `--yes`.  
6. **Verify** compares live destination to plan `after` states + unrelated snapshot.  
7. **Rollback** restores journaled operations (defaults + segment overrides), conflict detection, live verification.

## Concurrency model

Optimistic: fingerprint over full destination snapshot at plan time. Per-flag updates are not transactional — partial failure is reported explicitly.
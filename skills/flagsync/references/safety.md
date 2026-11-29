# Safety model

FlagSync layers **local** guards on top of Flagsmith ACLs and change requests. It does not replace them.

## Read vs write boundary

| Phase | Remote writes |
|-------|----------------|
| preflight, discover, compare, plan | **Never** |
| apply, rollback | Only after `approval-token approved` + matching `plan_fingerprint` |

## Production

Destination names matching `production`, `prod`, `live`, or `release` require `--approve-production`.

## Concurrency

Plans store `destination_fingerprint_at_plan`. Apply recomputes the fingerprint; mismatch → stale plan, no writes.

Remaining risk: changes between per-flag updates (not atomic). On failure, apply stops and reports partial success.

## Rollback

Uses `before` snapshots in the plan plus `apply_journal` (only ops that actually succeeded). Before rollback, compares live targeting/defaults to the post-promotion journal; conflicts block automatic restore and require a new reviewed recovery plan. After CLI restore, re-fetches configuration and verifies fingerprints — incomplete rollback returns `ok: false`. These checks are **not** a distributed lock or atomic transaction.

## CLI `--yes`

The Flagsmith CLI prompts before mutating flags. Agents must **not** pass `--yes` during discovery/compare/plan.

After a human approves a stored plan, `apply.py` and `rollback.py` append `--yes` to approved operations only — the approval token is the authorization boundary, not an invitation for autonomous production edits.

## Secrets

Plans redact keys in JSON on disk. Never commit `.flagsync/` or paste tokens into agent chat.
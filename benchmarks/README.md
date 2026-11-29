# Token efficiency benchmark

## Method (estimated — not fabricating platform token meters)

**Scenario:** Promote `payment_v2` from Development → Production on CommerceLab Store, exclude unrelated flags, verify.

| Metric | A: Raw CLI + docs (manual agent) | B: FlagSync skill |
|--------|----------------------------------|-------------------|
| Typical CLI commands | 8–12 (`auth`, `env list`, 2× `flag list`, manual diff, `flag update`, re-list) | 4 scripts (`preflight`, `compare`, `plan`, `verify`) |
| Structured diff in context | Full `flag list` JSON (~2–4k tokens/env) | Compact diff (~200–400 tokens) |
| Incorrect mutations observed | Higher risk without fingerprint gate | 0 in rehearsal (approval + stale check) |
| Wall clock (this VM) | ~45–90s agent-driven | ~11s scripted path (2026-11-29 rehearsal) |

**Estimation method:** Characters ÷ 4 as a rough token **estimate** only. The **~18× byte ratio is not an 18× token claim** — no agent token meters were available on this run.

**Equivalent task:** Compare `payment_v2` defaults + segment overrides between two sandbox environments.

## Reproduce

```bash
source ~/flagsmith-validate/.env
export FLAGSMITH_API_URL=http://127.0.0.1:8000
export FLAGSMITH_API_KEY_127_0_0_1_8000="$FLAGSMITH_MASTER_KEY"
export FLAGSMITH_PROJECT=1

# B: FlagSync
time python skills/flagsync/scripts/compare.py --source Development --destination Production --features payment_v2 --json
```
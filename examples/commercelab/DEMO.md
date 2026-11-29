# CommerceLab demo (self-hosted)

Uses existing `~/flagsmith-validate` stack — **do not** start a second Flagsmith.

## Setup

```bash
source ~/flagsmith-validate/.env
export FLAGSMITH_API_URL=http://127.0.0.1:8000
export FLAGSMITH_SDK_API_URL=http://127.0.0.1:8000/api/v1/
export FLAGSMITH_API_KEY_127_0_0_1_8000="$FLAGSMITH_MASTER_KEY"
export FLAGSMITH_PROJECT=1
npm i -g @flagsmith/cli@2
```

## Demo script

```bash
REPO=~/workspace/flagsync
$REPO/skills/flagsync/scripts/preflight.py --json
$REPO/skills/flagsync/scripts/compare.py --source Development --destination Production --match payment checkout --json
$REPO/skills/flagsync/scripts/plan.py --source Development --destination Production --match payment --exclude debug_mode --json
# Review plan_fingerprint + preserved sections — approve in chat
$REPO/skills/flagsync/scripts/apply.py --plan-id <id> --plan-fingerprint <fp> --approval-token approved --approve-production --json
$REPO/skills/flagsync/scripts/verify.py --plan-id <id> --json
flagsmith -e "$FLAGSMITH_ENV_PROD_KEY" evaluate --json 2>/dev/null || true
$REPO/skills/flagsync/scripts/rollback.py --plan-id <id> --plan-fingerprint <fp> --approval-token approved --approve-production --json
```

## Fixture intent

| Flag | Dev | Prod | Demo role |
|------|-----|------|-----------|
| payment_v2 | on | off | promote |
| homepage_headline | string diff | null | remote value |
| debug_mode | on | off | exclude |
| test1 | on | off | safe apply/rollback rehearsal |

Rehearsed 2026-11-29: `test1` enable → verify ok → rollback restored `enabled=false`.
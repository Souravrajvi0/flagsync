# CommerceLab / FlagSync demo (3-minute script)

**Instances:** self-hosted `~/flagsmith-validate` — disposable **`FlagSync Source` → `FlagSync Target`** (never Production for destructive tests).

**Features:** `payment_v2`, `express_checkout`, `discount_engine`, `fraud_detection`, `homepage_headline` (scalar), segment `flagsync_empty_all`.

## 1. Install (30s)

```bash
npx skills add Souravrajvi0/flagsync
npm i -g @flagsmith/cli@2
source ~/flagsmith-validate/.env
export FLAGSMITH_API_URL=http://127.0.0.1:8000
export FLAGSMITH_API_KEY_127_0_0_1_8000="$FLAGSMITH_MASTER_KEY"
export FLAGSMITH_PROJECT=1
```

## 2. Compare + selective plan (45s)

```bash
SKILL=skills/flagsync/scripts
$SKILL/flagsync.py compare --source "FlagSync Source" --destination "FlagSync Target" --match payment checkout --json
$SKILL/flagsync.py plan --source "FlagSync Source" --destination "FlagSync Target" --match payment --exclude debug_mode --json
$SKILL/flagsync.py plan --sync-segment payment_v2:flagsync_empty_all ...  # segment override sync
```

Show **`preserved`** targeting and **`destination_combined_fingerprint_at_plan`**.

## 3. Human approval (15s)

User confirms plan in chat → agent runs apply with **same fingerprint** only.

## 4. Apply + verify + evaluate (45s)

```bash
$SKILL/flagsync.py apply --plan-id … --plan-fingerprint … --approval-token approved --json
$SKILL/flagsync.py verify --plan-id … --identity demo-user --json
```

## 5. Stale plan + rollback (45s)

Mutate target override → apply rejected (`stale: true`). Rollback prior promotion with approved rollback script.

## Evidence for judges

- GitHub [#542](https://github.com/Flagsmith/flagsmith/issues/542), [#1472](https://github.com/Flagsmith/flagsmith/issues/1472), [#7072](https://github.com/Flagsmith/flagsmith/issues/7072)
- Live CLI: `flagsmith flag list --feature`, `flag update --segment`
- Tests: `pytest tests/unit` (mocked) + `pytest tests/integration -m integration` (live sandbox)
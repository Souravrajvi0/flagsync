# FlagSync — genuine acceptance transcript (2026-11-29)

Disposable environments only: **FlagSync Source** / **FlagSync Target**.  
**CommerceLab Development** and **Production** were not mutated.

Human approval was obtained in Cursor chat before each mutating step (not simulated).

---

## 1. Reject idempotent plan

| Field | Value |
|-------|--------|
| Plan ID | `6c4c31c4-685e-43d2-a9cf-3fd994e88dd9` |
| Action | **Rejected** — segment `before`/`after` identical |
| Apply | **Not executed** |

---

## 2. Fixture preparation (sandbox)

- `payment_v2` default: **enabled** on Source and Target  
- `flagsync_empty_all` override: **enabled** (Source), **disabled** (Target)  
- `flagsync_dest_only_staging` on Target: **disabled** (preserved, dest-only)

---

## 3. Promotion plan (approved by user in chat)

| Field | Value |
|-------|--------|
| Plan ID | `4d942deb-a72e-4990-ac5c-7d39f80e9d07` |
| Plan fingerprint | `8dbf6dc37fe1ba68b198b2f2785cd47ffd70768a0ffb01580cc132a0c7fc2bdf` |
| Destination combined FP (at plan) | `81344ff2e8446ce977d703e53a686887f6ffac3cff8b580f6cdbe834824375c8` |

Segment change on Target: `flagsync_empty_all` **disabled → enabled**.

### Apply result

```json
{
  "ok": true,
  "stale": false,
  "applied": [
    {
      "feature": "payment_v2",
      "op": "segment_override_sync",
      "segment": "flagsync_empty_all"
    }
  ],
  "failures": []
}
```

### Apply journal (excerpt)

`post_promotion_targeting.payment_v2.flagsync_empty_all.enabled`: **true**

### Verify after apply

```json
{ "ok": true, "mismatches": [] }
```

### SDK evaluate (FlagSync Target, host-root SDK URL)

```json
{
  "name": "payment_v2",
  "enabled": true,
  "value": null,
  "reason": "TARGETING_MATCH; segment=flagsync_empty_all"
}
```

---

## 4. Rollback (separate user approval in chat)

Same plan ID and fingerprint.

### Rollback result

```json
{
  "ok": true,
  "complete": true,
  "verification_mismatches": [],
  "restored_operations": [
    {
      "op": "segment_override_sync",
      "cli": ["flag", "update", "payment_v2", "--segment", "flagsync_empty_all", "--disable"]
    }
  ],
  "failures": []
}
```

### Live Target after rollback

- Default `payment_v2`: **on**
- `flagsync_empty_all`: **enabled false**
- `flagsync_dest_only_staging`: **enabled false**
- Targeting fingerprint matches plan `rollback_targeting_snapshot` (**restored**)

### SDK evaluate after rollback

```json
{
  "name": "payment_v2",
  "enabled": false,
  "value": null,
  "reason": "TARGETING_MATCH; segment=flagsync_empty_all"
}
```

**Note:** `verify.py` against the *promotion* plan after rollback correctly reports mismatches vs promoted `after` state; rollback verification uses `rollback_core.verify_rollback` (`verification_mismatches: []`).

---

## 5. Plan builder idempotency fix

Commit `d84b2bd`: `--sync-segment` with matching source/destination override fingerprints is recorded in `skipped[]`, not emitted as a no-op promotion.

## 6. Regression tests

Full suite run: **24 passed** — see `benchmarks/pytest-final-2026-11-29.txt` in repo after final commit.

Artifacts on VM: `~/.flagsync-demo-acceptance/` (`apply-result.json`, `rollback-result.json`, plan JSON).
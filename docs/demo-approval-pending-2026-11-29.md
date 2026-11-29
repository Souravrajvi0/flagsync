# Agent demo — STOP before apply (acceptance fixture)

**Rejected plan:** `6c4c31c4-685e-43d2-a9cf-3fd994e88dd9` (idempotent segment before/after). **Not applied.**

## Pending promotion (meaningful diff)

| Field | Value |
|-------|--------|
| Source | FlagSync Source |
| Destination | FlagSync Target |
| Feature scope | `payment_v2` |
| Segment sync | `payment_v2:flagsync_empty_all` |
| `plan_id` | `4d942deb-a72e-4990-ac5c-7d39f80e9d07` |
| `plan_fingerprint` | `8dbf6dc37fe1ba68b198b2f2785cd47ffd70768a0ffb01580cc132a0c7fc2bdf` |
| `destination_combined_fingerprint_at_plan` | `81344ff2e8446ce977d703e53a686887f6ffac3cff8b580f6cdbe834824375c8` |

**Segment change:** `flagsync_empty_all` override **disabled → enabled** on Target.

**Store path:** `~/.flagsync-demo-acceptance/plans/4d942deb-a72e-4990-ac5c-7d39f80e9d07.json`

Await explicit human approval before `--approval-token approved`.
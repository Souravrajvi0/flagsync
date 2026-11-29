# Agent demo — STOP before apply (hotfix)

This run **does not** pass `--approval-token approved`. Apply and rollback require your reply in chat.

## Promotion plan (sandbox)

| Field | Value |
|-------|--------|
| Source | FlagSync Source |
| Destination | FlagSync Target |
| Feature scope | `payment_v2` |
| Segment sync | `payment_v2:flagsync_empty_all` (all-matching **demo** segment — not a trait-based premium cohort) |
| `plan_id` | `6c4c31c4-685e-43d2-a9cf-3fd994e88dd9` |
| `plan_fingerprint` | `a74fa1b8fb7c473f70285397e4c96eb608ef47ebb70b0b427e9d781a3438d395 |
| `destination_combined_fingerprint_at_plan` | `c417c25dd0ffe54fb9a6cff80c0a3eaaab837a5246c9d358ea88a5af90aa2cf8` |

**Operations:** 0 default changes; 1 segment override sync (environment-level only).

## After you approve

The agent will run:

```bash
python scripts/apply.py --plan-id 6c4c31c4-685e-43d2-a9cf-3fd994e88dd9 \
  --plan-fingerprint a74fa1b8fb7c473f70285397e4c96eb608ef47ebb70b0b427e9d781a3438d395 \
  --approval-token approved --json
```

Then `verify.py`, then prepare a **separate** rollback plan and request approval again before `rollback.py`.

## Evaluate note

Self-hosted evaluation works when `FLAGSMITH_SDK_API_URL=http://127.0.0.1:8000` (host root). Do not set it to `/api/v1/`.
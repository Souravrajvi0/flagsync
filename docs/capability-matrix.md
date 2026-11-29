# Supported configuration matrix (hotfix)

| Configuration | Compare | Promote default | Promote segment override | Preserve dest-only | Verify |
|---------------|---------|-----------------|--------------------------|-------------------|--------|
| Boolean enabled (default) | yes | yes (`flag update --enable/--disable`) | — | yes | yes |
| Scalar remote value | yes | yes (`--value`, `--type`) | yes on override | yes | yes |
| Segment override state/value | yes (content) | preserve default | yes (`--sync-segment feat:seg`) | yes | yes |
| Identity overrides | read (`flag list --feature --identities`) | not written | not written | read/check fingerprint | partial |
| Segment rule trees (project) | read (`segment get`) | **not modified** | fingerprint only | n/a | n/a |
| Multivariate weights | report type diff | blocked | blocked | — | — |
| Dependencies | API passthrough (read) | not promoted | — | — | — |
| Missing feature on dest | report | not auto-created | — | — | — |

**Stale detection:** `destination_combined_fingerprint_at_plan` (defaults + targeting in plan scope).

**Rollback:** defaults + environment segment overrides (restore or delete new override); post-apply journal + live re-fetch verification. Conflict guard compares live targeting to post-promotion snapshot — **not** a distributed lock or transaction.

**Evaluate:** `flagsmith evaluate` on self-hosted requires `FLAGSMITH_SDK_API_URL` at host root; misconfigured `/api/v1/` produces HTTP 405.

**Not verified:** Flagsmith SaaS-only change requests, identity override promotion, cross-project segment ID copy.
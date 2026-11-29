# Discovery and normalization

## Fetch

`discover.py` calls `flagsmith -e <key> flag list --json` and normalizes each row.

## Fields (MVP)

| Field | Compare | Promote |
|-------|---------|---------|
| `enabled` | yes | yes (`flag update --enable/--disable`) |
| `value` (string/scalar) | yes | yes (`--value`, `--type`) |
| `segment_overrides` (env-level) | fingerprint + diff | optional promote via `--sync-segment NAME` (v0.2) |
| `identity_overrides` count | report | preserved |
| Multivariate weights | unsupported | blocked |
| Dependencies | read via `flagsmith api` if needed | not promoted in MVP |

## Null vs false vs empty

Normalization does **not** coerce `null` to `false` or `""`. Comparison uses canonical JSON equality.

## Pagination

`flag list` returns the full environment document for this CLI version. If the API paginates in future, use `flagsmith api` with `page`/`page_size` before normalize (see troubleshooting).

## Volatile ids

Numeric feature ids and timestamps are dropped from normalized snapshots when absent from CLI list output.
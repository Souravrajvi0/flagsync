# Flagsmith CLI reference (FlagSync)

Install: `npm i -g @flagsmith/cli` (v2+). Legacy npm package `flagsmith-cli` 0.2.x is **not** supported.

## Context

| Variable | Purpose |
|----------|---------|
| `FLAGSMITH_API_URL` | Admin API host root (`https://api.flagsmith.com` or `http://127.0.0.1:8000`) — **not** `/api/v1` |
| `FLAGSMITH_SDK_API_URL` | SDK/edge base for `evaluate` — self-hosted: **same host root as admin** (`http://127.0.0.1:8000`), not `/api/v1/` |
| `FLAGSMITH_PROJECT` | Project id or name |
| `FLAGSMITH_ENVIRONMENT` | Client-side environment key for flag commands |
| `FLAGSMITH_API_KEY_<host>` | Master API key when OS keychain unavailable |

## Read paths

```bash
flagsmith auth status --json
flagsmith -p "$PROJECT" environment list --json --jq '.[] | {id, name}'
flagsmith -e "$ENV_KEY" flag list --json --jq '.[] | {feature, enabled, value, segment_overrides}'
flagsmith -e "$ENV_KEY" flag get checkout_v2 --json
flagsmith evaluate --identifier user-1 --json
```

## Write paths (apply stage only)

```bash
flagsmith -e "$DEST_KEY" flag update checkout_v2 --enable
flagsmith -e "$DEST_KEY" flag update discount_rate --value 15 --type integer
```

API passthrough when no native command exists:

```bash
flagsmith api api/v1/projects/1/features/ --json
```

Confirm paths against your server version before POST/DELETE.

## FlagSync scripts

All accept `--json` and reuse the same `FLAGSMITH_*` context. Plans live under `~/.flagsync/plans/` (mode 0600, secrets redacted).
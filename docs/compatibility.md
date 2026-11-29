# Compatibility

## Tested

| Component | Version / notes |
|-----------|-----------------|
| `@flagsmith/cli` | v2.0.0 |
| Python | 3.11 (scripts stdlib-only) |
| Flagsmith | Self-hosted CommerceLab instance (`http://127.0.0.1:8000`) |
| Cursor Cloud Agent | Skill layout per agentskills.io |

## Agents

| Agent | Status |
|-------|--------|
| Cursor (Cloud / private worker) | Tested — scripts invoked via shell |
| Other agents supporting `npx skills add` | Expected compatible; not individually verified |

## Install paths

```bash
npx skills add Souravrajvi0/flagsync
```

Or clone and reference `skills/flagsync/` directly.

## Cloud vs self-hosted

Set `FLAGSMITH_API_URL` to the **host root** (no `/api/v1`). For headless hosts, set `FLAGSMITH_API_KEY_<host>` to a Master API key. Never commit keys; never paste into agent chat.
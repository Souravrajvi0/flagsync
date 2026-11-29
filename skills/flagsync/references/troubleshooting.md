# Troubleshooting

## `invalid character '<' looking for beginning of value`

`FLAGSMITH_API_URL` likely includes `/api/v1`. Use host root only: `http://127.0.0.1:8000`.

## OS keychain unavailable

Set `FLAGSMITH_API_KEY_<host_with_underscores>` to a Master API key (see `flagsmith auth status` hint). On headless VMs, prefer Master keys over pasting user passwords into chat.

## Plan stale at apply

Another user changed the destination. Re-run `compare.py` and `plan.py`; obtain a new fingerprint.

## `flagsmith` not found

Install `@flagsmith/cli` v2 globally or ensure `npx @flagsmith/cli` is on PATH.

## Segment override sync requested

Tracked by Flagsmith issues #542, #1472, #5231. FlagSync reports and blocks unsafe copy; use native `flag update --segment` only after manual segment identity verification (P1).
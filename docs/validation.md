# Validation

Summary of how FlagSync was exercised on self-hosted Flagsmith. No credentials or environment SDK keys appear in this document; plan files on disk are redacted and mode `0600` (see [safety-model.md](safety-model.md)).

## Automated tests

| Suite | Scope |
|-------|--------|
| Unit (`tests/unit/`) | Compare, plan builder, rollback journal, redaction, targeting helpers |
| Integration (`tests/integration/`) | Live workflow against disposable **FlagSync Source** / **FlagSync Target** environments only |

**Recorded run:** 24 passed — log: [`benchmarks/pytest-final-2026-11-29.txt`](../benchmarks/pytest-final-2026-11-29.txt).

CI runs unit tests by default; integration tests require a configured Flagsmith instance and sandbox env vars.

## Payload benchmark (bytes, not LLM tokens)

Scoped compare output vs raw CLI dumps: **399 B** vs **7172 B** (~18×) — [`benchmarks/results-2026-11-29.txt`](../benchmarks/results-2026-11-29.txt).

## End-to-end workflow (live sandbox)

**Demo walkthrough:** https://youtu.be/RJ7rkMkGms0

The following was performed with **explicit human approval before each mutation** (not auto-approved by the agent).

| Step | Outcome |
|------|---------|
| Idempotent segment plan | Rejected; apply not run when `before`/`after` overrides match |
| Promotion | One `--sync-segment` override applied on Target (`payment_v2` / demo segment); preserved dest-only targeting unchanged |
| Verify after apply | `ok: true`, no mismatches |
| Rollback | Restore completed; `verification_mismatches: []` |
| SDK evaluate | Used host-root `FLAGSMITH_SDK_API_URL` on self-hosted; reasons reflected targeting match |

Sandbox fixture names and flag keys match [examples/commercelab/DEMO.md](../examples/commercelab/DEMO.md).

## Issue alignment (partial — upstream not closed)

| Issue | FlagSync scope |
|-------|----------------|
| [#542](https://github.com/Flagsmith/flagsmith/issues/542) | Selective promote workflow |
| [#1472](https://github.com/Flagsmith/flagsmith/issues/1472) | Environment-level segment override sync only |
| [#7072](https://github.com/Flagsmith/flagsmith/issues/7072) | Plan JSON with before/after snapshots |
| [#5231](https://github.com/Flagsmith/flagsmith/issues/5231) | Rule fingerprints read-only |

Background: [research.md](research.md).
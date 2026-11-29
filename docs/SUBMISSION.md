# Track 4 submission — FlagSync

## Executive summary

**FlagSync — Move feature flags between environments without moving mistakes.**

FlagSync is an installable Agent Skill that enables coding agents to safely compare, synchronize and promote Flagsmith feature configurations between environments.

Inspired by longstanding developer requests dating back to 2021, FlagSync uses the official Flagsmith CLI v2 to deliver a complete, approval-gated workflow: discovery, comparison, promotion planning, human approval, execution, verification and rollback.

It supports selective feature promotion, scalar configuration values, environment-level segment override synchronization, targeting preservation, stale-plan detection and conflict-aware rollback.

Validated through **24 passing** regression tests and a genuine human-approved live promotion and rollback on self-hosted Flagsmith, FlagSync also produces approximately **18× smaller comparison payloads (bytes measured)** than the benchmarked raw CLI output—not measured LLM token savings.

No additional backend, dashboard or custom AI service is required.

**GitHub:** https://github.com/Souravrajvi0/flagsync  
**Demo video:** https://youtu.be/RJ7rkMkGms0

---

**Repo:** https://github.com/Souravrajvi0/flagsync  
**Release branch:** `main` (merged 2026-11-29, commit `9f4dd35`)  
**Install:** `GIT_CONFIG_GLOBAL=/dev/null npx skills add https://github.com/Souravrajvi0/flagsync.git#main -y` (or `bash install-skill.sh main`)

## Judging criteria

### 1. End-to-end workflow ✅

Discover → compare → plan → human approve → apply → verify → rollback.  
**Video:** https://youtu.be/RJ7rkMkGms0  
Evidence: [docs/demo-transcript-acceptance-2026-11-29.md](demo-transcript-acceptance-2026-11-29.md) (genuine chat approvals + apply/rollback) and earlier [docs/demo-transcript-2026-11-29.md](demo-transcript-2026-11-29.md).

### 2. Token efficiency ✅

Measured compact JSON **399 B** vs raw CLI dumps **7172 B** (`benchmarks/results-2026-11-29.txt`). Token counts: **estimate only** (documented).

### 3. Creative CLI usage ✅

`flag list --feature`, `flag update --segment`, `segment get` (rules fingerprint read-only), `auth status`.

### 4. Production safety ✅

- Human approval before `--approval-token approved`  
- Combined fingerprint stale detection (includes same-count targeting drift)  
- Sandbox-only live tests (`FlagSync Source` / `FlagSync Target`)  
- No `--yes` on CLI until post-approval apply/rollback scripts  
- Secret redaction in plan files (`_keys`, tokens, and environment SDK keys)  
- Documented limits: promoting/clearing typed remote values via CLI; rollback reports unsupported clear when needed  

## GitHub issues (partially addressed — not closed)

| Issue | Scope |
|-------|--------|
| [#542](https://github.com/Flagsmith/flagsmith/issues/542) | Selective promote workflow via agent skill |
| [#1472](https://github.com/Flagsmith/flagsmith/issues/1472) | **Partial:** env-level segment override sync; not project-wide rule sync |
| [#7072](https://github.com/Flagsmith/flagsmith/issues/7072) | **Partial:** plan JSON with before/after overrides |
| [#5231](https://github.com/Flagsmith/flagsmith/issues/5231) | **Read-only** rule fingerprints; no rule mutation |

## Test summary

| Suite | Count |
|-------|-------|
| Unit | 12 |
| Integration (live) | 12 |
| **Total** | **24** (`benchmarks/pytest-final-2026-11-29.txt`, 2026-11-29) |

Verified segment rollback, mixed rollback, conflict guard, and `evaluate` with correct `FLAGSMITH_SDK_API_URL`.
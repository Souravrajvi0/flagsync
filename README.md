# FlagSync

**Track 4 · WeMakeDevs Toggle Wars** — Safely promote Flagsmith configurations between environments with an [Agent Skill](https://agentskills.io/specification) and [**@flagsmith/cli**](https://flagsmith.github.io/flagsmith-cli/) v2.

## 1. The problem

Multi-year requests for environment sync ([#542](https://github.com/Flagsmith/flagsmith/issues/542)), segment overrides ([#1472](https://github.com/Flagsmith/flagsmith/issues/1472)), per-feature migration ([#7072](https://github.com/Flagsmith/flagsmith/issues/7072)), and safe diffs ([#6303](https://github.com/Flagsmith/flagsmith/issues/6303)). Clone/import paths are risky ([#7166](https://github.com/Flagsmith/flagsmith/issues/7166)).

**FlagSync does not close upstream issues** — it adds an agent-native, approval-gated workflow on top of the official CLI.

## 2. Install (one command)

```bash
GIT_CONFIG_GLOBAL=/dev/null npx skills add https://github.com/Souravrajvi0/flagsync.git#main -y
```

Pinning `main` ensures the full script bundle (verified rollback, targeting) until the skills.sh index refreshes. Shorthand `npx skills add Souravrajvi0/flagsync -y` may lag behind GitHub `main`.

Shortcut:

```bash
bash install-skill.sh main
```

If `git-lfs` / `post-checkout` errors appear, see **[docs/INSTALL.md](docs/INSTALL.md)** (VM-global Git `hooksPath`, not the repo).

```bash
npm i -g @flagsmith/cli@2
```

Installed location: `.agents/skills/flagsync/` (scripts run as `python scripts/flagsync.py …`).

## 3. Natural language examples

| You say | Agent does |
|---------|------------|
| Compare FlagSync Source and Target for payment flags | `compare --match payment` |
| Promote payment_v2 and sync the all-matching demo segment override (`flagsync_empty_all`); preserve other targeting | `plan` + `--sync-segment payment_v2:flagsync_empty_all` → show plan → **wait for your approval** |
| Verify the promotion | `verify --plan-id …` |
| Rollback the last promotion | `rollback` with same fingerprint + approval |

The agent must **not** pass `--approval-token approved` without your explicit consent.

## 4. Workflow

`Discover → Compare → Plan → Approve → Apply → Verify → Rollback`

- Selective defaults + optional **environment-level** segment override sync  
- Targeting **content** fingerprints (same-count drift → stale plan)  
- Combined fingerprint stale guard  
- Verified rollback for defaults **and** supported segment overrides (re-fetch + fingerprint check; not a distributed lock)
- Rollback blocked when destination targeting diverged after promotion (new recovery plan required)

## 5. Supported vs not supported

| Supported | Not supported (Phase 3 freeze) |
|-----------|-------------------------------|
| Boolean/scalar defaults | Multivariate weights |
| `--sync-segment feat:seg` override state | Project-wide segment **rule** mutation |
| Read/compare identity overrides | Identity override **writes** |
| Sandbox-only integration tests | Cross-instance migration, GitOps platform |

Full matrix: [docs/capability-matrix.md](docs/capability-matrix.md)

## 6. Safety & auth (self-hosted)

```bash
export FLAGSMITH_API_URL=http://127.0.0.1:8000   # not /api/v1
export FLAGSMITH_API_KEY_127_0_0_1_8000=<master-key>
export FLAGSMITH_PROJECT=1
```

Details: [docs/safety-model.md](docs/safety-model.md)

## 7. Tests (measured 2026-11-29)

```bash
pytest tests/ -q
```

**24 passed** — see `benchmarks/pytest-final-2026-11-29.txt`. Live tests use **FlagSync Source / Target** only — not CommerceLab Production.

## 8. Benchmark (bytes measured — tokens estimated)

| Path | Payload | Wall (scoped compare) |
|------|---------|------------------------|
| FlagSync compare JSON | **399 B** | **~6.4 s** |
| Raw `flag list` + `--feature` dumps | **7172 B** | manual multi-call |

See `benchmarks/results-2026-11-29.txt`. Byte ratio ≈ **18×**; **not** measured agent tokens.

## 9. Demo & submission

- **Demo video:** https://youtu.be/RJ7rkMkGms0
- Live transcript: [docs/demo-transcript-2026-11-29.md](docs/demo-transcript-2026-11-29.md)  
- Video script: [docs/VIDEO_SCRIPT.md](docs/VIDEO_SCRIPT.md)  
- Submission: [docs/SUBMISSION.md](docs/SUBMISSION.md)  
- CommerceLab sandbox: [examples/commercelab/DEMO.md](examples/commercelab/DEMO.md)

## 10. Known limitations

- Set **`FLAGSMITH_SDK_API_URL=http://127.0.0.1:8000`** (host root) for self-hosted `flagsmith evaluate`; `/api/v1/` often returns HTTP 405 or HTML. Config compare/verify is separate from effective identity evaluation.  
- Segment override rollback uses `flag delete <feature> --segment <name>` for overrides created during promotion; project segment **definitions** are never deleted.  
- Partial apply writes `apply_journal` with only completed ops; rollback restores that subset only.  
- Issues **#5231 / #1472 partially** addressed at environment override layer only.  

MIT — [LICENSE](LICENSE)
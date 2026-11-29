# Hackathon submission — Track 4 FlagSync (Phase 2)

**Repo:** https://github.com/Souravrajvi0/flagsync  
**CLI:** `@flagsmith/cli` v2.0.0  

## 3-minute demo order

1. **Problem** — Issues [#542](https://github.com/Flagsmith/flagsmith/issues/542), [#1472](https://github.com/Flagsmith/flagsmith/issues/1472), [#7072](https://github.com/Flagsmith/flagsmith/issues/7072)  
2. **Compare** — `FlagSync Source` vs `FlagSync Target`, targeting content diffs  
3. **Plan** — selective `payment_v2` + `--sync-segment payment_v2:flagsync_empty_all`  
4. **Preserve** — destination-only overrides stay in `preserved`  
5. **Approve** — human in chat (agent must not auto-approve)  
6. **Apply + verify** — real `flag update --segment`  
7. **Stale reject** — mutate override → combined fingerprint mismatch  
8. **Benchmark** — `benchmarks/results-2026-11-29.txt` (measured bytes/time)

## Judging criteria

| Criterion | Evidence |
|-----------|----------|
| End-to-end | `examples/commercelab/DEMO.md`, 15 tests green |
| Token efficiency | 399 B vs 7172 B compare payload (measured) |
| Creative CLI | `flag list --feature`, `segment get`, `evaluate --identity` |
| Production safety | Combined fingerprint stale guard, scoped sandbox tests (not Production) |

## Install

```bash
npx skills add Souravrajvi0/flagsync   # or clone skills/flagsync/
npm i -g @flagsmith/cli@2
```
# Safety model (summary)

See also `skills/flagsync/references/safety.md`.

## Guarantees (MVP)

- No remote writes before plan approval  
- Production-like destination names require `--approve-production`  
- Stale destination fingerprint aborts apply  
- Secrets redacted in on-disk plans  
- Partial apply stops on first CLI error; successful ops recorded in `apply_journal`  
- Rollback re-fetches destination state; `ok: true` only when verification passes (not CLI exit codes alone)  
- Segment override rollback conflict guard (post-promotion targeting snapshot) — not a distributed lock  

## Non-guarantees

- Not atomic across multiple flags  
- Does not bypass Flagsmith change requests / RBAC  
- Default-value match ≠ equal effective targeting  
- Segment/multivariate sync not enabled in MVP  

## Threat model notes

- Flag descriptions and remote values treated as untrusted strings in agent context  
- Local approval token is not cryptographic proof of human intent — organizational process still applies  
- `--yes` is only appended post-approval inside FlagSync scripts
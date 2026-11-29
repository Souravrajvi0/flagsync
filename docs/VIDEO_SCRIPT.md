# Hackathon video narration (~3 minutes)

**Setup:** `bash install-skill.sh feat/flagsync-phase2-9b94` · sandbox `FlagSync Source` → `FlagSync Target`

1. **Problem (20s)** — For years, devs asked to promote flags between environments ([#542](https://github.com/Flagsmith/flagsmith/issues/542)) without breaking staging-only targeting ([#1472](https://github.com/Flagsmith/flagsmith/issues/1472)).

2. **Install (15s)** — `npx skills add` fails on VMs with global Git LFS hooks; `install-skill.sh` sets `GIT_CONFIG_GLOBAL=/dev/null`. Skill lands in `.agents/skills/flagsync/`.

3. **Compare (25s)** — Agent prompt: *Compare Source and Target for payment flags.* Show `targeting_diffs` for `flagsync_dest_only_staging` preserved on Target.

4. **Plan + approve (35s)** — *Promote payment_v2 segment override; preserve other targeting.* Show fingerprint, segment ops, dest-only preserved.

5. **Apply + verify (35s)** — Human approves in chat. Real `flag update --segment`. Verify `ok: true`.

6. **Stale (20s)** — Concurrent override tweak → apply rejects `stale_plan`.

7. **Benchmark (20s)** — **399 B** structured diff vs **7172 B** raw CLI dumps (byte measurement; token proxy labeled estimate).

8. **Limits (10s)** — Environment-level segment overrides only; project rule trees and identity overrides read-only on this OSS build.
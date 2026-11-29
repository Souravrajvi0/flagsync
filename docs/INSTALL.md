# Installation

## One command (default branch: `main`)

```bash
npx skills add Souravrajvi0/flagsync -y
```

**Pinned install** (when the default branch or skills.sh registry lags):

```bash
GIT_CONFIG_GLOBAL=/dev/null npx skills add https://github.com/Souravrajvi0/flagsync.git#main -y
# or: bash install-skill.sh main
```

Also requires the Flagsmith CLI:

```bash
npm i -g @flagsmith/cli@2
```

## Root cause: install failure on this VM (Git LFS message)

The **flagsync repository does not use Git LFS** (no `.gitattributes` LFS entries).

The failure came from the **machine-global** Git setting:

```ini
[core]
    hooksPath = /home/ec2-user/githooks
```

The hook `githooks/post-checkout` runs `git lfs post-checkout` and **exits 2** when `git-lfs` is missing. Any `git clone` on this VM (including the skills installer) hits that hook.

**This is not modified by FlagSync** — do not change global Git config unless you choose to.

### Workarounds (pick one)

| Approach | Command |
|----------|---------|
| **Recommended for this VM** | `GIT_CONFIG_GLOBAL=/dev/null npx skills add Souravrajvi0/flagsync -y` |
| Per-clone | `git -c core.hooksPath= clone …` |
| System | Install `git-lfs` |

### Verified install output (2026-11-29)

```
◇  Installed 1 skill
    → ./.agents/skills/flagsync
```

Installed layout:

```
.agents/skills/flagsync/
├── SKILL.md
├── scripts/          # runnable from skill root
├── references/
└── assets/
```

Run scripts from anywhere:

```bash
python "$HOME/.agents/skills/flagsync/scripts/preflight.py" --json
# or use scripts/flagsync.py when cwd is the skill folder
```

## Self-hosted auth

```bash
export FLAGSMITH_API_URL=http://127.0.0.1:8000   # no /api/v1 suffix
export FLAGSMITH_API_KEY_127_0_0_1_8000=<master-api-key>
export FLAGSMITH_PROJECT=1
```

Never commit keys; never paste into agent chat.
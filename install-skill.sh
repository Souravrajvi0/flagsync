#!/usr/bin/env bash
# Install FlagSync without VM-global git hooks that require git-lfs (see docs/INSTALL.md).
set -euo pipefail
REF="${1:-feat/flagsync-phase2-9b94}"
export GIT_CONFIG_GLOBAL=/dev/null
if [[ "$REF" == "main" ]]; then
  exec npx --yes skills add "https://github.com/Souravrajvi0/flagsync.git#main" -y
fi
exec npx --yes skills add "https://github.com/Souravrajvi0/flagsync.git#${REF}" -y
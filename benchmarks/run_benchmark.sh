#!/usr/bin/env bash
# Reproducible timing benchmark (not token meters).
set -euo pipefail
source ~/flagsmith-validate/.env
export FLAGSMITH_API_URL=http://127.0.0.1:8000
export FLAGSMITH_API_KEY_127_0_0_1_8000="$FLAGSMITH_MASTER_KEY"
export FLAGSMITH_PROJECT=1
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SK="$ROOT/skills/flagsync/scripts"

echo "=== B: FlagSync (compare+plan, read-only) ==="
/usr/bin/time -f 'wall_sec=%e' "$SK/compare.py" --source "FlagSync Source" --destination "FlagSync Target" --features payment_v2 --json >/tmp/fsync-compare.json
/usr/bin/time -f 'wall_sec=%e' "$SK/plan.py" --source "FlagSync Source" --destination "FlagSync Target" --features payment_v2 --json >/tmp/fsync-plan.json
BYTES_B=$(wc -c < /tmp/fsync-compare.json)
echo "compare_json_bytes=$BYTES_B"

echo "=== A: raw CLI (approximate manual agent path) ==="
TMP=/tmp/fsync-cli-bench
mkdir -p "$TMP"
for key in jv9ivDTKGrvKWsaD82KrkK Rez8y9jXxHiSFghPFGHwUj; do
  flagsmith -e "$key" flag list --json >"$TMP/$key.json"
  flagsmith -e "$key" flag list --feature payment_v2 --json >"$TMP/$key-seg.json" 2>/dev/null || true
done
BYTES_A=$(cat "$TMP"/*.json | wc -c)
echo "raw_cli_json_bytes=$BYTES_A"
echo "Note: token counts unavailable from CLI; bytes/4 is a rough proxy (see benchmarks/README.md)"
#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir "$out/proofs"
export LEAN_PATH="$out"
(
  cd "$root"
  for name in Primitives Guild GuildHistory GuildPlanes GuildBytes GuildPredictive GuildTables GuildRecipes GuildOptimization GuildDiscovery; do
    lean -DwarningAsError=true -o "$out/proofs/$name.olean" "proofs/$name.lean"
  done
)
for report in "$@"; do
  python3 "$root/optimization/guild_proofs.py" "$report" > "$out/Claims.lean"
  lean -DwarningAsError=true "$out/Claims.lean"
done

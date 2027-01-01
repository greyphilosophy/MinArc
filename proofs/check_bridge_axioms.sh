#!/usr/bin/env bash
# The external x86 model uses a different Lean version from MinArc.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bash research/shortest_x86/rattle/prepare.sh "$work/rattle"
model="$work/rattle/x86-model/x86/lean"
export LEAN_PATH="$model/.lake/build/lib/lean"
lean_bin=$(cd "$model" && elan which lean)
{
  echo 'import Lean'
  cat research/shortest_x86/rattle/Bridge.lean
  cat <<'LEAN'

open Lean in
run_cmd do
  let env ← getEnv
  for (name, info) in env.constants.map₂.toList do
    unless info.isUnsafe do
      for dep in ← collectAxioms name do
        unless [``propext, ``Classical.choice, ``Quot.sound].contains dep do
          throwError "unexpected axiom {dep} in {name}"
  IO.println "BRIDGE_AUDITED"
LEAN
} > "$work/Bridge.lean"
"$lean_bin" -DwarningAsError=true "$work/Bridge.lean" | tee "$work/report"
grep -qx BRIDGE_AUDITED "$work/report"

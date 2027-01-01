#!/usr/bin/env bash
# Audit all non-unsafe declarations in the isolated Mathlib subproject.
set -euo pipefail
cd "$(dirname "$0")/mathlib"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
{
  echo 'import Lean'
  echo 'import MinArcMath'
  cat <<'LEAN'

open Lean in
run_cmd do
  let env ← getEnv
  let mut checked := 0
  for (name, info) in env.constants.map₁.toList do
    if (`MinArc.Math).isPrefixOf name && !info.isUnsafe then
      checked := checked + 1
      for dep in ← collectAxioms name do
        unless [``propext, ``Classical.choice, ``Quot.sound].contains dep do
          throwError "unexpected axiom {dep} in {name}"
  if checked == 0 then
    throwError "no MinArc.Math declarations found"
  IO.println s!"MATHLIB_AUDITED {checked}"
LEAN
} > "$work/Audit.lean"
lake env lean -DwarningAsError=true "$work/Audit.lean" | tee "$work/report"
grep -qE '^MATHLIB_AUDITED [1-9][0-9]*$' "$work/report"

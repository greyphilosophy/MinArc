#!/usr/bin/env bash
# Audit each tracked source, including modules absent from the umbrella import.
set -euo pipefail
cd "$(dirname "$0")/mathlib"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
audit_source() {
  local src=$1 dest="$work/Audit.lean"
  {
    echo 'import Lean'
    # Preserve anonymous examples as declarations during the audit.
    sed -E 's/^([[:blank:]]*)example([[:space:]]|$)/\1private def _auditExample\2/' "$src" |
      awk '{sub(/private def _auditExample/, "private def auditExample" NR); print}'
    cat <<'LEAN'

open Lean in
run_cmd do
  let env ← getEnv
  -- map₂ contains declarations introduced in this module, including private names.
  let roots := env.constants.map₂.toList.filterMap fun (n,i) =>
    if i.isUnsafe then none else some n
  let (_, state) := ((roots.forM CollectAxioms.collect).run env).run {}
  for dep in state.axioms do
    unless [``propext, ``Classical.choice, ``Quot.sound].contains dep do
      throwError "unexpected axiom {dep}"
  IO.println s!"MATHLIB_AUDITED {roots.length}"
LEAN
  } > "$dest"
  lake env lean -R "$work" -DwarningAsError=true "$dest" > "$work/report" 2>&1 ||
    { cat "$work/report"; return 1; }
  cat "$work/report"
  grep -qE '^MATHLIB_AUDITED [0-9]+$' "$work/report"
}

git ls-files -z -- '*.lean' > "$work/sources"
test -s "$work/sources"
while IFS= read -r -d '' src; do
  echo "Auditing $src"
  audit_source "$src"
done < "$work/sources"

# A new namespace must never bypass the audit. Require the specific failure.
echo 'axiom OutsideAudit.forbidden : False' > "$work/probe"
if audit_source "$work/probe" > "$work/result" 2>&1; then
  echo "Unexpectedly accepted an unapproved axiom" >&2
  exit 1
fi
grep -Fq 'unexpected axiom OutsideAudit.forbidden' "$work/result" ||
  { cat "$work/result"; exit 1; }

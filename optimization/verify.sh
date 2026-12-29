#!/usr/bin/env bash
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
mkdir "$build/proofs"
export LEAN_PATH="$build"
(
  cd "$root"
  for module in Primitives Length Knowledge Joint Optimize; do
    lean -DwarningAsError=true -o "$build/proofs/$module.olean" "proofs/$module.lean" >&2
  done
)
python3 "$root/optimization/optimizer.py" "$@" --verify

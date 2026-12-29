#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")/.."
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
mkdir "$build/proofs"
export LEAN_PATH="$build"
lean -DwarningAsError=true -o "$build/proofs/Primitives.olean" proofs/Primitives.lean
lean -DwarningAsError=true -o "$build/proofs/Length.olean" proofs/Length.lean
lean -DwarningAsError=true proofs/LengthTests.lean

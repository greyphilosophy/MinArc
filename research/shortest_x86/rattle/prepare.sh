#!/bin/sh
# Run with Lean 4.33.1 (or elan). Use a new directory outside the checkout.
set -eu
target=${1:?provide a new directory for Rattle}
rev=3237c1496bb7566637d2bacf51c67d8c984d4e56
mkdir "$target"
cd "$target"
git init --quiet
git remote add origin https://github.com/anthropics/rattle.git
git sparse-checkout init --cone
git sparse-checkout set x86-model/x86/lean x86-model/x86/docs x86-model/third_party/xed/x86/lean
git fetch --depth=1 --filter=blob:none origin "$rev"
git checkout --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$rev"
cd x86-model/x86/lean
lake build X86.Isa
printf 'Use --rattle %s/.lake/build/lib/lean\n' "$PWD"

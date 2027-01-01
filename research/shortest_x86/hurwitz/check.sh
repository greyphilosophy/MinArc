#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
for module in Hurwitz Guarantees Replay Port Automatic; do
    lean -DwarningAsError=true -o "$tmp/$module.olean" "$module.lean"
done
lean -DwarningAsError=true --run Trace.lean > "$tmp/spec"
python3 -c 'from search import tables; print(tables())' > "$tmp/tables.h"
gcc -O2 -Wall -Werror -I "$tmp" trace.c -o "$tmp/trace"
"$tmp/trace" > "$tmp/actual"
diff -u "$tmp/spec" "$tmp/actual"

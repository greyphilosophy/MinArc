#!/usr/bin/env bash
# Supply original c.C, d and BOOK1.
set -euo pipefail
if [ "$#" != 3 ] && [ "$#" != 4 ]; then echo 'expected c.C, d, BOOK1, [output.csv]' >&2; exit 2; fi

sourcefile=$(realpath "$1")
stream=$(realpath "$2")
book=$(realpath "$3")
if [ "$#" = 4 ]; then trace=$(realpath -m "$4"); fi
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
adapter="$work/adapter"
cp -R research/splice "$adapter"
mkdir "$work/proofs" "$work/ref" "$work/alt"
export LEAN_PATH="$work"
lean -DwarningAsError=true -o "$work/proofs/Witness.olean" proofs/Witness.lean
lean -DwarningAsError=true -o "$work/proofs/Splice.olean" proofs/Splice.lean
bash "$adapter/lens/build.sh" "$sourcefile"
PYTHONPATH="$adapter" python3 - "$stream" "$book" "$work" <<'PY'
from pathlib import Path
import sys
import ks
import check
stream,book,d=map(Path,sys.argv[1:])
raw=stream.read_bytes()
ks.require(ks.sha(raw)==ks.RAW)
ks.probe(stream,d/'ref',9216)
compact=ks.recode(raw,d/'ref/bits.csv')
ks.require(ks.sha(compact)=='430781b705be6a5085ac8d752d2c4d488998281c82d365d84a05c81371dfebf5')
(d/'compact.ks').write_bytes(compact)
(d/'alt/input').write_bytes(compact[1:])
ks.probe(d/'alt/input',d/'alt',9216,compact[0]-144)
print(check.compare(raw,book.read_bytes(),d/'ref',d/'alt'))
PY
lean -DwarningAsError=true --run proofs/SpliceReplay.lean "$work/ref/bits.csv" "$stream" "$work/compact.ks"
for unit in Primitives Length ChampionBudget; do
  lean -DwarningAsError=true -o "$work/proofs/$unit.olean" "proofs/$unit.lean"
done
lean -DwarningAsError=true --run proofs/ChampionTrace.lean "$work/ref/bits.csv" "$stream"
if [ "$#" = 4 ]; then
  (set -C; cat "$work/ref/bits.csv" > "$trace")
fi

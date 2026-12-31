#!/bin/bash
# In a fresh copy only. Choose an existing trace directory or give a new path.
set -eu
cd "$(dirname "$0")"
if [ -e out ]; then echo "Move out/ aside in a scratch copy before rerunning." >&2; exit 1; fi
if [ ! -d "$1" ]; then
  mkdir "$1"
  python3 recapture.py "$1" "$2"
fi
python3 capture.py "$1"
python3 reverse.py "$1"
python3 check_gradient.py "$1"
python3 -m unittest -v test_synthesis
python3 control.py "$1" "$2"
python3 fit.py "$1" "$2"
python3 palette.py "$1" "$2"
python3 certificate.py
winner=$(python3 -c "from certificate import *; print(min(assemble(),key=lambda r:r['total'])['plan']['name'])")
python3 tracecheck.py "out/$winner" "$1" "$2" --out rerun-trace.json
if [ "${3:-}" = --native ]; then
  python3 replay.py "out/$winner/winner.run" "$2" --out rerun-native.json
fi

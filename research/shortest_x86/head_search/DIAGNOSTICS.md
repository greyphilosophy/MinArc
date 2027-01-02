# Spark agent task — diagnose the twelve frozen Calgary forecasts

Run once on **spark-c8ad** with the existing joint cache from the successful
twelve-forecast check. Use the commit in this page's GitHub URL. No second
Spark, training, SIGNALS, corpus download, GPU or forecast transfers are needed.
Keep other workloads at their existing priority. Allow 2 GiB free RAM and
an executable local temporary directory. Preserve all private inputs.

## 1. Checkout and locate the joint cache

From an existing MinArc clone, run the following in Bash. Set REV to the
40-character commit immediately following /blob/ in the URL for this page.
The two result directories from the original shards are incomplete. Use
the combined minarc-oracle directory. If several exist, set CACHE to
the verified joint directory before running. If it is missing, stop and report.

```bash
set -euo pipefail
umask 077
: "${REV:?Set REV from the instructions URL}"
git fetch origin feature/gpu-training
job=$(mktemp -d "$HOME/minarc-diagnostics.XXXXXXXX")
git worktree add --detach "$job/src" "$REV"
cd "$job/src"
test "$(git rev-parse HEAD)" = "$REV"
if [[ -z "${CACHE:-}" ]]; then
  shopt -s nullglob
  choices=("$HOME"/minarc-oracle.*/)
  [[ ${#choices[@]} == 1 ]] || { echo 'Set CACHE to the verified joint directory'; exit 1; }
  CACHE=${choices[0]}
fi
test -d "$CACHE"
git rev-parse HEAD
uname -m
g++ --version
python3 --version
python3 -m unittest research.shortest_x86.head_search.test_diagnostics
```

## 2. Replay and report

```bash
start=$SECONDS
ionice -c 3 nice -n 19 python3 -m research.shortest_x86.head_search.diagnose \
  "$CACHE" > "$job/diagnostics.json"
echo "Elapsed $((SECONDS-start)) seconds"
python3 - "$job/diagnostics.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert (r['forecasts'],r['coded'])==(12,18014432)
assert r['plans']['single_keep']['main']==493002
assert r['plans']['hindsight']['main']==466012
print('Shared failures',r['totals'])
for name,row in r['plans'].items():
    print(name,row['main'],row['saved_bytes'])
print('Best causal probe',r['best_causal_probe'])
print('Expanded Q24 floor',r['expanded_floor_bytes'])
print('Return',sys.argv[1])
PY
```

Return **diagnostics.json**, commit, host, compiler and Python versions,
elapsed time, exit status and any errors. Stop after the replay. No native
packaging, merging or uploads of traces, binaries or ordered data. If any
hash or assertion fails, report the error without bypassing it.

## What this measures

1. Shared failures by file. An event is all_wrong if all forecasts gave
   the observed bit less than half probability. Severe means below 1/16.
2. Disagreement. The spread bins use the maximum minus minimum Q15 index.
   opportunity_q24 measures the difference between single_keep and hindsight.
3. Causal routing. Global and file/confidence/spread routers choose the lowest
   discounted past charge with first-index tie breaking. All plans predict
   before observing the current outcome. The discount retains 63/64 per visit
   apart from integer rounding.
4. Missing contexts. Compare four damped corrections of single_keep, keyed by
   file, previous 8 or 12 event bits, or previous 8 baseline errors, together
   with current confidence and spread. History includes implied object bits.
   Only coded events update risk and correction tables. Compare savings on
   shared failures with the cost on all other events.
5. Architecture search. The adaptive probe selects among baseline, two routers
   and four corrections using past charge. Expanded floor adds the corrections
   to the frozen hindsight menu. It is a lower bound only. Never add the
   individual extra_hindsight_gain_q24 values because improvements overlap.

Divide Q24 charges by 134217728 for byte equivalents. Plans report actual
arithmetic lengths with termination. Replay checks all nine streams against
the same outcomes. The stored forecasts supply side information. These tests
do not transmit the models, verify standalone recovery or prove a universal
limit on causal prediction. The 61,369 fixed bytes and reader costs would
still need to be paid.

## Local pilot

The [pilot](pilot.json) used the four archived forecasts only across all
18,014,432 coded events. There were 1,191,597 shared failures including
72,440 severe ones. History12 used 492,970 arithmetic bytes versus 493,002
for single_keep. The 32-byte gain leaves a strict packed budget of 14,799
bytes. This probe uses forecast spread, so access to all its inputs must
also be priced. The expanded charge floor was 470,412 bytes. The twelve-way
run must use its own results. The pilot informed the choice of damping and
is exploratory, not a held-out evaluation.

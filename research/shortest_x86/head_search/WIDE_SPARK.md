# Spark agent — 22,000 words with residual and specialized heads

Run on **spark-c8ad** using the existing private twelve-forecast joint cache
and the original SIGNALS. Use the 40-character commit after `/blob/` in this
page's URL as REV. No GPU or second host is necessary. Protect existing jobs
and private inputs. Allow 2 GiB free disk, 4 GiB memory headroom and an
executable temporary directory. The four new forecasts train serially.
Do not copy forecasts into Git. Return the small aggregate report only.

## 1. Prepare an isolated checkout

Run in Bash from an existing MinArc clone. Set CACHE if the machine has
multiple joint directories and set SIGNALS if the file is in a custom path.

```bash
set -euo pipefail
umask 077
: "${REV:?Set REV from this page URL}"
git fetch origin feature/gpu-training
job=$(mktemp -d "$HOME/minarc-wide.XXXXXXXX")
echo "$job"
git worktree add --detach "$job/src" "$REV"
cd "$job/src"
test "$(git rev-parse HEAD)" = "$REV"
git rev-parse HEAD
uname -m
g++ --version
python3 --version
SIGNALS=${SIGNALS:-"$HOME/minarc-inputs/SIGNALS"}
test -f "$SIGNALS"
if [[ -z "${CACHE:-}" ]]; then
  shopt -s nullglob
  choices=("$HOME"/minarc-oracle.*/)
  [[ ${#choices[@]} == 1 ]] || { echo 'Set CACHE to the verified joint cache'; exit 1; }
  CACHE=${choices[0]}
fi
test -d "$CACHE"
python3 -m unittest research.shortest_x86.head_search.{test_wide,test_search,test_joint,test_diagnostics,test_twelve}
```

## 2. Run full Calgary

```bash
start=$SECONDS
ionice -c 3 nice -n 19 python3 research/shortest_x86/frontier_cli.py \
  head-search wide "$job/results" "$CACHE" "$SIGNALS"
echo "Elapsed $((SECONDS-start)) seconds"
python3 - "$job/results/wide.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert len(r['rows'])==8 and len(r['envelope'])==25
assert r['control']['raw']['main']==493002
assert r['control']['long20']['main']==492914
assert r['rows']['v22000_h00']['long20']['main']==493475
assert r['envelope'][11]['replay']==466012
for n,row in r['rows'].items():
    print(n,row['raw']['main'],row['long20']['main'],row['seconds'])
    for k in ('raw','long20'):
        a=row[k]
        assert sum(g['coded'] for g in a['groups'])==18014432
        assert a['max_packed_to_win']+a['main']==507745
for i in (11,15,24):
    print('Cumulative forecasts',i+1,r['envelope'][i])
print('Return',sys.argv[1])
PY
```

## 3. Report

Send **wide.json**, host, commit, compiler and Python versions, elapsed time,
exit status, test count and any errors. Preserve the complete results
directory, SIGNALS, forecasts and receipts privately. Stop after the
arithmetic benchmark. Never bypass a missing input or failed comparison.

The first twelve oracle rows must reproduce the existing reference.
The next four add new raw forecasts. The last nine add the independently
filtered single-bank control and all eight filtered neural forecasts.
Hindsight is diagnostic only. The floor and replay columns can differ.

| Name suffix | Four-head configuration |
|---|---|
| h00 | Shared word prediction |
| h02 | Three specialist histories plus a generalist |
| h16 | Cumulative residual readouts |
| h18 | Both specialization and residual readouts |

Run both 4,096 and 22,000 slots. The target combination is v22000_h18.
Four cached designs are reused, so their timings exclude forecast training.
Long20 here uses only that design's forecast and past bits, with no spread
or additional predictor inputs. The two controls plus sixteen alternatives
each cover both neural coding groups. GEO and PIC remain separate fixed
paths. A packed budget is the maximum cost for a strict win against 569,115
bytes assuming a compiled-in choice, not an executable size measurement.
Native reader pricing and isolated recovery are separate x86-64 operations.

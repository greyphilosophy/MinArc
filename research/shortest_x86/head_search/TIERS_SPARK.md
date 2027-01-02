# Spark agent — joint tier and width search on full Calgary

Run on **spark-c8ad** using the existing private twelve-forecast joint cache
and the original SIGNALS. Use the 40-character commit after `/blob/` in this
page's URL as REV. No GPU or second host is necessary. Protect existing jobs
and private inputs. Allow 5 GiB free disk, 4 GiB memory headroom and an
executable temporary directory. The 33 forecasts train serially.
Do not copy forecasts into Git. Return the small aggregate report only.

## 1. Prepare an isolated checkout

Run in Bash from an existing MinArc clone. Set CACHE if the machine has
multiple joint directories and set SIGNALS if the file is in a custom path.

```bash
set -euo pipefail
umask 077
: "${REV:?Set REV from this page URL}"
git fetch origin feature/gpu-training
job=$(mktemp -d "$HOME/minarc-tiers.XXXXXXXX")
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
python3 -m unittest research.shortest_x86.head_search.{test_tiers,test_wide,test_search,test_joint,test_diagnostics,test_twelve}
```

## 2. Run full Calgary

```bash
start=$SECONDS
ionice -c 3 nice -n 19 python3 research/shortest_x86/frontier_cli.py \
  head-search tiers "$job/results" "$CACHE" "$SIGNALS"
echo "Elapsed $((SECONDS-start)) seconds"
python3 - "$job/results/tiers.json" <<'PY'
import json,sys
from pathlib import Path
from research.shortest_x86.head_search import tiers
p=Path(sys.argv[1])
r=json.loads(p.read_text())
rows=r['rows']
assert r['grid']=={n:list(x) for n,x in tiers.GRID.items()}
assert set(rows)==set(tiers.GRID)|{tiers.CONTROL}
assert [r['baseline'][k]['main'] for k in ('raw','long20')]==[493002,492914]
assert rows[tiers.CONTROL]['raw']['forecast']==tiers.DIGEST
for n,row in rows.items():
    f=p.parent/(n+'.forecast')
    assert f.stat().st_size==72089984
    assert tiers.wide.twelve.o.digest(f)==row['raw']['forecast']
    print(n,row['raw']['main'],row['long20']['main'],row['seconds'])
    for k in ('raw','long20'):
        a=row[k]
        assert [g['coded'] for g in a['groups']]==[15875936,2138496]
        assert a['max_packed_to_win']+a['main']==507745
prices=sorted((row[k]['main'],n,k) for n,row in rows.items() for k in ('raw','long20'))
assert list(prices[0])==r['best_so_far']
print('Best including uniform control',prices[0])
print('Top five tiered', [x for x in prices if x[1]!=tiers.CONTROL][:5])
print('Return',p)
PY
```

## 3. Report

Return **tiers.json**, host, commit, compiler and Python versions, elapsed
time, exit status, test count (including skips), and any errors. Lean is
optional on ARM. Preserve the private raw forecasts, inputs and existing
cache. Stop after arithmetic replay. If interrupted, label the report
partial and return the last completed row. Allow several hours uninterrupted.

## Interpretation

The model name gives hot count, warm count, then hot, warm and cold word
widths. All 22,000 slots compete in one distribution once occupied.
The cold count is 22,000 minus the first two counts. The four 512-unit
residual byte heads stay fixed. Unknown words use the full shared projection.
Resident vectors use nested prefixes for both scoring and gradient updates.
Inactive weights survive rank changes. Eviction clears the victim's weights.
Move to front only after training. No ranks or pretrained weights are sent.

The grid crosses hot counts 128 and 512, warm counts 1,024 and 4,096,
hot widths 32 and 64, warm widths 80 and 128, cold widths 64 and 256.
The matched untiered v22000_h16 control uses width 80 (493,478 raw and
493,393 filtered). Compare all 66 streams with both single-bank controls.
The 569,115-byte standalone reference includes 61,369 fixed bytes.
A packed budget is a strict ceiling for beating it, not a reader measurement.
[Lean](TierWidths.lean) checks the grid, rank permutation, width bounds
and conditional cost comparison. It does not predict the losses.

For subsequent Linux x86-64 pricing only, substitute a grid name and its
raw forecast. Omit --long20 for an unfiltered finalist. Each run needs
a fresh output path and verifies the cheapest of four layouts in isolation.

    python3 research/shortest_x86/frontier_cli.py head-search wide-native WORK SEED CALGARY RAW_FORECAST tier_128_1024_64_128_256 --long20

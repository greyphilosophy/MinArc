# Spark agent — joint causal search on full Calgary

Use **spark-c8ad only**. Reuse the preserved joint directory from the successful
twelve-forecast replay. Do not train, retrieve SIGNALS, transfer files between
hosts, or replace any receipt. Use Python 3.11+, g++ with C++17, at least
2 GiB free RAM and an executable temporary directory. Preserve existing jobs.

## 1. Check out this exact revision

Run from a MinArc clone in Bash. Set REV to the 40-character commit after
`/blob/` in the link that supplied these instructions. If several cache
directories exist, set CACHE to the previously verified joint cache first.

```bash
set -euo pipefail
umask 077
: "${REV:?Set REV from this page's URL}"
git fetch origin feature/gpu-training
job=$(mktemp -d "$HOME/minarc-joint.XXXXXXXX")
git worktree add --detach "$job/src" "$REV"
cd "$job/src"
test "$(git rev-parse HEAD)" = "$REV"
if [[ -z "${CACHE:-}" ]]; then
  shopt -s nullglob
  candidates=("$HOME"/minarc-oracle.*/)
  [[ ${#candidates[@]} == 1 ]] || { echo 'Identify the verified joint cache'; exit 1; }
  CACHE=${candidates[0]}
fi
test -d "$CACHE"
git rev-parse HEAD
uname -m
g++ --version
python3 --version
python3 -m unittest research.shortest_x86.head_search.test_joint \
  research.shortest_x86.head_search.test_diagnostics \
  research.shortest_x86.head_search.test_twelve \
  research.shortest_x86.head_search.test_search
```

## 2. Run the joint benchmark

The cache must contain twelve .forecast files, including single_keep and
shared22000, plus the ten original shard receipts. The command validates the
hashes, file identifiers and outcomes before accepting results. Use a new
output file. Stop and report any error without disabling a check.

```bash
start=$SECONDS
ionice -c 3 nice -n 19 python3 research/shortest_x86/frontier_cli.py \
  head-search joint "$CACHE" > "$job/joint.json"
echo "Elapsed $((SECONDS-start)) seconds"
python3 - "$job/joint.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert (r['forecasts'],r['coded'],len(r['plans']))==(12,18014432,37)
assert (r['wrong'],r['severe'])==(1162617,70694)
assert r['plans'][0]['main']==493002
assert r['plans'][32]['main']==492968
assert r['frozen_charge_q24']==62547020749018
for k in ('best_gated','best_equal_reader','expanded_floor'):
    print(k,r[k])
print('Return',sys.argv[1])
PY
```

Return **joint.json**, commit, host, compiler and Python versions, elapsed time,
exit status, test counts and errors. Preserve the cache unchanged. Stop after
the benchmark. Do not send ordered forecasts, traces or binaries.

## Reading the results

1. Shared failures are counted in 192 groups by source file, forecast spread
   and the two preceding baseline error bits. Spread boundaries are 128,
   1,024 and 4,096 Q15 index units. A severe miss assigns the actual outcome
   less than 1/16 probability under every frozen forecast.
2. Correction gating uses discounted previous Q24 gains by file, baseline
   confidence, spread and recent misses. Select the highest positive score
   in a subset. Ties favor the first feature. Otherwise use single_keep.
3. Each removal penalty measures the increase in hindsight charge if one
   forecast disappears. Tied winners contribute zero. This differs from
   ordered incremental savings.
4. Contexts in mask order are History12, hashed 20-bit history, two separated
   six-bit windows, file-relative phase plus eight recent bits, and the last
   bit seen after a matching tagged 24-bit history. These are transformed
   prediction events. They do not encode literal word boundaries.
5. Codes 0–31 cover every gated subset. Codes 32–36 apply each raw correction
   alone. All 37 arithmetic streams are encoded and decoded. The equal-reader
   ranking charges 61,369 fixed bytes and one plan byte. Compare each
   max_packed_to_win with the actual reader cost before claiming savings.
   Divide Q24 quantities by 134,217,728 for byte equivalents. Do not sum
   overlapping extra gains. The expanded floor is conditional on these
   new contexts, which differ from the preceding diagnostics.

The joint replay uses the 12 neural file streams of full Calgary. GEO and
PIC are separate fixed paths. The supplied forecasts are side inputs. This
is a causal arithmetic benchmark, not standalone ELF verification.

# Cross-check twelve forecasts on full Calgary

Use one Spark for the joint replay. It must see the same decision index from
every model. Copy five files and their five receipts privately from the other
host. Keep the original results in place. No GPU, seed, ELF or corpus download
is required. Work on a little-endian Linux host with g++, Python 3.11+ and
about 1.5 GB free on disk plus at least 2 GiB free RAM.

From the updated PR checkout on spark-c8ad, set SIGNALS to the same private
file used at 5659209. Use the authorized SSH route to spark-cc28. These
commands assume the same home-relative results directory on both hosts.

```bash
set -euo pipefail
umask 077
git rev-parse HEAD
g++ --version
python3 --version
export SIGNALS="${SIGNALS:-$HOME/minarc-inputs/SIGNALS}"
src=minarc-head-results-5659209
cache=$(mktemp -d "$HOME/minarc-oracle.XXXXXXXX")
echo "$cache"
for n in incumbent h01 h04 h16 h15; do
  cp "$HOME/$src/$n.forecast" "$HOME/$src/$n.json" "$cache/"
done
for n in h00 h02 h08 h31 h11; do
  scp "spark-cc28:$src/$n.forecast" "spark-cc28:$src/$n.json" "$cache/"
done
```

Optionally copy existing verified single_keep.forecast and shared22000.forecast
into the cache before running. Otherwise the command below regenerates them
from SIGNALS. The ten files already include both incumbent and h00 (shared4096).
Do not count either twice. A failed or missing receipt must stop the run.

```bash
ionice -c 3 nice -n 19 python3 -m research.shortest_x86.head_search.twelve \
  "$cache" --signals "$SIGNALS" > "$cache/report.json"
cat "$cache/report.json"
```

Return report.json, the commit, host, compiler version, elapsed time and any
errors. Keep forecasts, SIGNALS and original receipts private. The report
contains only hashes, labels, counts and costs. A failure should be reported
without changing flags, pins or receipts. The runner never needs GitHub
credentials once the checkout is present.

The first four rows must replay to 493002, 490765, 479408 and 474246 bytes.
Each following row adds one forecast. The changed count depends on order.
The final pointwise charge minimum does not. The floor uses Q24 units and
the upper endpoint is an actual arithmetic replay with hindsight.
Arithmetic decoding here has access to the chosen probabilities. It does
not recover the inputs without them or certify a standalone executable.

The final command compares every row with the pinned x86-64 receipt.
Expected last row: h04, floor and replay both 466012. A nonzero exit after
printing the JSON still means validation failed. Send the JSON and the
error for diagnosis. Do not replace the expected hashes.

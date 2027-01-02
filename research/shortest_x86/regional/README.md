# Local adaptation of the specialized Calgary mixer

This opt-in search starts from the width-256 four-carry neural reader
in ../fisher. The original generator and default archive path are unchanged.
It ports the three moving averages from ../capacity/Plasticity.lean.
Unlike the book1 family, this reader has one forecast with 16 additive
context contributions. Each monitor follows a mixer slot across successive
hashed rows. Neither state nor thresholds are transmitted in the stream.

For slot j use the teacher log odds plus hidden[j], the slot's dot product
before the correction. Use the reader's approximate power function and
score the observed bit from that probability. Sum eight fixed-point surprise
charges (512 units/bit, capped at 16 bits/decision). Read the old rate
before observing the bit. At byte completion only, update fast and slow
averages at 1/32 and 1/512 with truncating division. The gap signal is
fast minus slow strictly greater than 1.85 bits. Smooth its indicator at
1/64. All registers start at zero. Unlike the book1 control's initial
rate phase, this reader uses its original step with 4,096 bytes of warmup.

A qualifying gap sets slow to fast and clears persistence. It changes
only the corresponding mixer's update for the following 1,024 bytes.
The first 4,096 bytes following the alarm cannot retrigger it. Other
slots keep their own clocks. A monitor costs six unsigned words per slot
(384 bytes of logical runtime state across 16 slots, before compiler
optimization). The predictor and correction still share learned history.
There is no claim that changing one slot cannot affect future forecasts.

| Mode | Minimum persistence | Multiplier during burst |
|---|---:|---:|
| base | Disabled | 1 |
| gap | 0 | 4 |
| half | 256/512 | 4 |
| persistent | 384/512 | 4 |
| damped | 384/512 | 1/4 |

## Reproduce

On Linux x86-64 with GCC 14.2 and Lean 4.19, use a fresh OUT, the pinned
571,239-byte SEED, the 14 original files in CAL matching research/calgary.sha256,
and the expanded causal SIGNALS cache pinned by suffix/screen.py.
Run from the repository root. Do not commit corpus, cache or executables.

```sh
for mode in base gap half persistent damped; do
  python3 -m optimization.x86 regional-mixer "$OUT" "$SEED" "$CAL" "$SIGNALS" "$mode"
done
python3 -m optimization.x86 regional-mixer verify "$OUT" "$CAL"
lean -DwarningAsError=true "$OUT/RegionalPrices.lean"
```

For a check without those inputs use

```sh
python3 -m optimization.x86 regional-mixer audit
python3 -m unittest research.shortest_x86.regional.test_regional
lean -DwarningAsError=true research/shortest_x86/regional/RegionalPrices.lean
```

The test compiles Plasticity.lean into a temporary import path, checks Mixer.lean
and compares monitor fields with the generated C++ on 10,000 synthetic bytes.
The fixed-point bounds and next-byte timing are formal. Float parity is tested,
and prices and standalone behavior are empirical. The cost certificate covers
the measured grid only.

## Full Calgary measurements

| Policy | Main bytes | Packed bytes | Other bytes | ELF bytes | Extra |
|---|---:|---:|---:|---:|---:|
| base | 492931 | 14817 | 61369 | 569117 | 0 |
| gap | 493503 | 15007 | 61369 | 569879 | 762 |
| half | 493290 | 15020 | 61369 | 569679 | 562 |
| persistent | 493076 | 15019 | 61369 | 569464 | 347 |
| damped | 492973 | 15015 | 61369 | 569357 | 240 |

Each row takes its cheapest orientation and packing key (two of each).
The packed cost covers the compressed reader and 4,800 bytes of geo.
The remaining fixed cost is 37,467 geo + 4,573 side + 18,249 raster +
1,080 framing bytes. The main stream includes arithmetic termination.
The parameters compile into the reader. No external model, alarm stream
or selector is required.

Requiring 75% persistence saved 415 bytes compared to the ungated 4x
response. Every adaptive policy increased both arithmetic group losses.
Even if the extra reader cost vanished, none would win on these streams.
The unmodified winner matches the earlier 569,117-byte SHA-256.
This does not address finer multipliers, alternative gap statistics or
retraining the four recurrent groups directly.

The price ledger includes setup, forecast, recoding and repacking costs.
Across five modes these totaled 2,334.78 CPU seconds (parent plus child
user and system). The seed, signal preparation, development and proofs
are separate. Compare CPU time with care as the runs shared the machine.

Each mode's cheapest ELF independently emitted the 3,141,622 manifest
bytes in order with empty environment, empty working directory and stdin
from /dev/null. The other 15 layouts were priced only. Successful serial
replays cost 6,494.80 CPU seconds in total, with peak child RSS up to
888,248 KiB. Six interrupted attempts (signal 9) consumed 6,753.24 more
CPU seconds and are excluded from the successful timings. The receipts
include per-mode wall time, CPU seconds and peak RSS in KiB. The control
was rebuilt byte-for-byte before the final replay.

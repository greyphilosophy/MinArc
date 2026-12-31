# Adaptive learning-rate discovery

Run from the repository root with the [prediction prerequisites](PREDICTION.md).

```sh
python3 -m optimization.x86 output-rate /path/to/calgary fresh-directory
cd research/shortest_x86/output_search
python3 test_rate.py
python3 rate_check.py
lean -DwarningAsError=true AdaptiveRate.lean
lean -DwarningAsError=true RateMinimum.lean
```

The command also accepts individual files under 16 MiB. It runs generated
native code. The checker validates the published Calgary ledger and accepts
an optional --image argument for comparing the winning executable.

The control reproduces independent direct model 9. Every candidate keeps
its order mask, hash table, features and three mixer banks. The optimizer
compares complete linked Linux images and retains the first minimum.

* Age lowers the gain with row visits. Energy lowers it with feature power.
  Error responds to a smoothed absolute prediction error.
* Agreement compares each gradient to a decaying trace on that row.
  Warm adds a fast start. Specialize reduces global and increases local gains.
* Competition runs shifts 13, 12 and 14 in parallel, selecting by discounted
  approximate log loss before observing each bit. Blend averages the same
  forecasts with weights halving every eight excess discounted bits.
* Screened compares 24 gain triples on the first 128 KiB by packet length.
  The initial 12 favored the highest global choice, so the grid was extended
  to 24. The 29,916-byte prefix winner uses gains 9, 6 and 6 in eighths
  of the control step after 64 fast updates per row. The constants are
  compiled into the reader and charged. Only this prefix winner advances.

Lean covers bounded gains, clipping, discounted selection, blending,
causal updates and finite minimization. Prices and native semantics remain
external evidence. The full minimum covers the ten emitted images, excluding
other schedules and the 23 prefix alternatives without full replays.
The measured run combined separate batches. The command runs them serially.

| Policy | Packet | Overhead | ELF | Native CPU s | Row CPU s |
|---|---:|---:|---:|---:|---:|
| fixed | 700403 | 2085 | 702488 | 82.272 | 112.099 |
| age | 702024 | 2144 | 704168 | 78.239 | 129.664 |
| energy | 703771 | 2149 | 705920 | 40.03 | 71.871 |
| error | 716631 | 2161 | 718792 | 34.882 | 154.918 |
| agreement | 707341 | 2235 | 709576 | 73.971 | 123.394 |
| warm | 707369 | 2263 | 709632 | 55.894 | 94.687 |
| specialize | 880437 | 2259 | 882696 | 54.66 | 114.793 |
| competition | 700634 | 2326 | 702960 | 49.208 | 104.229 |
| blend | 700618 | 2390 | 703008 | 158.273 | 225.515 |
| screened | 754150 | 2170 | 756320 | 69.408 | 114.871 |

The winner was fixed at 702,488 bytes. All ten executables
reconstructed the 14 files in manifest order (3,141,622 bytes) exactly.
Successful stages totaled 1,341.115 CPU seconds including
94.799 for screening and
696.837 for native decoding.
Peak recorded child RSS across the full builds was 73,216 KiB.
The ledger includes compilation, packet generation, linking, comparison
and driver time. Wall measurements overlap. RSS is per process. Totals
exclude development tests, CI, proof checking, final report generation
and incomplete attempts interrupted before counters were saved. Total
session CPU is unknown. Timings under shared load are descriptive only.

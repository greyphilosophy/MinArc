# Plan 26 expression sharing

The seven-bank plan in the [architecture grammar](README.md) saves 80 main
bytes over the previous 571,259-byte winner. Before these changes it pays
107 more bytes for the packed reader. The optimizer now searches the
closure of four source rewrites and extracts by complete executable length.

* Match the two ordered gain calculations after normalizing the destination
  and the local declaration. Outline them once and keep the two calls in order.
* Use the existing row-pointer array with seven additional slots. The 16
  original pointers and seven new pointers have disjoint indices.
* Narrow the seven route indices to bytes.
* Flatten the bank and route indices into one index.

All 16 distinct forms are reached. This is bounded equality saturation in
the pinned source grammar. It does not search arbitrary C++ or x86 programs.
The gain calculation still runs twice on different inputs. Factoring shares
instructions without changing the arithmetic order or training trajectory.

| Form | Packed reader | Complete file |
|---|---:|---:|
| Plan 26 with positional masks | 13,348 | 571,286 |
| Shared gain | 13,318 | 571,256 |
| Shared pointer array | 13,345 | 571,283 |
| Shared gain and pointer array | 13,315 | 571,253 |

The other costs are 1,080 bytes of loader and masks, 37,781 seismic,
496,255 main including objects, 4,573 side and 18,249 stored picture
bytes. Four terminal zero bytes are implicit. No cache or selector ships.
Total improvement over the previous winner is six bytes.

## Search and verification

The independent exhaustive run completed all 16 loader handoffs. A second
run used no prior packed prices. The host packer stops once committed bytes
reach the best earlier packed length, since the remaining components are
fixed and ties retain the first candidate. It still compiles each unique
reader. It cut 13 branches before completing packaging and matched the
exhaustive image byte for byte. The bounds are late in the packer, so timing
differences on a shared host should not be extrapolated as a stable speedup.

Sharing.lean proves factoring under function equality, stateful replay under
step equality, index bounds, the monotone cutoff and the measured price
minimum. Compiler correctness and measurement are external assumptions.
The selected source regenerated all 18,022,496 forecast records with exactly
the original digest. The other variants were checked at loader handoff.

## Reproduction

From research/shortest_x86 on Linux x86-64 with Python 3.11+, GCC 14.2
and binutils, use the 571,320-byte hidden control, Calgary directory and
the inputs directory from the predictor-branches benchmark. The latter
contains 26-2.run, signals and levels. Use a new output directory.

```sh
python3 frontier_cli.py sharing
python3 frontier_cli.py sharing CONTROL CALGARY CACHE OUT
chmod +x OUT/5/image
python3 classes/verify_native.py OUT/5/image CALGARY OUT/native.json
```

The first command audits the published evidence. The second rebuilds the
seed, searches, and compares the winner's forecast trace. To rerun exhaustive
extraction, call sharing.solve with prune=False and the prepared seed.
The final command compares the selected standalone executable's output
byte for byte with the manifest-checked corpus.

## Cost boundary

Each cost triple in sharing.json is elapsed, user CPU and system CPU in
seconds. The exhaustive run used 213.376 CPU seconds in two batches
(325.372 elapsed) and the cutoff run 85.104 CPU seconds (114.031 elapsed).
Rebuilding the seed took 0.801 CPU seconds and checking the forecast 26.935.
Search includes compilation, compression and handoff checks. The runs
reuse existing signals, main stream and picture data. Prior fitting, cache
generation, unrelated exploration, development and CI are excluded.

The winning ELF handed off an inner reader byte-identical to a fresh build.
A separate instrumented build then used the regenerated forecasts, checked
the file and outcome at each step and reproduced all 3,141,622 bytes of
the 14 manifest-verified Calgary files. That check, including a repeat
forecast regeneration, used 235.872 CPU seconds. Five unassisted executions
ended with signal 9 and no output, consuming 1,366.249 CPU seconds.
There is no successful standalone timing or standalone verification claim.
The measured total including those attempts is 1,928.338 CPU seconds.

The independently developed shared-corrections search in PR #99 reports
571,239 bytes. This Plan 26 minimum is 14 bytes larger and applies only
to the rewrite menu here.

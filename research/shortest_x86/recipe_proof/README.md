# Recursive prefix search on Calgary

Run the offline proof with Lean 4.19.0 on PATH. Regeneration also needs
Linux x86-64, gcc with POPCNT support, the private 569449-byte calibration
ELF (SHA-256 in results.json) and the 14 originals in research/calgary.sha256.

```sh
python3 research/shortest_x86/frontier_cli.py recipe-proof
python3 -m unittest research.shortest_x86.recipe_proof.test_search
python3 research/shortest_x86/frontier_cli.py recipe-proof NEW_DIRECTORY PRIVATE_SEED CALGARY
```

The fresh command checks the seed digest before execution, captures the
586666-byte inner image at loader handoff, and reproduces the control
byte for byte. The full arithmetic stream and inner decoder stay fixed.
It repacks the decoder prefix, checks every improvement at handoff and
runs the final standalone executable against the manifest-checked corpus.
The private seed, decoded files, executables and intermediate images are
not repository inputs to CI.

## What was searched

* Recursive.lean defines an expression as a seed, a bit flip, composition
  of two edits by XOR, or a request for the longer reader. There is no
  depth limit. Seven bits select 16 rates (99 through 129 in odd steps of
  two trillionths) and three independent swaps of zero-based mask slots
  (1,4), (12,13), (20,21). The latter change the hashed context predictors.
  Each expression normalizes to a key and a reader flag. Lean synthesizes
  a representative per key and proves that every key is reachable.
* Bounds.lean recursively combines child lower bounds by minimum. It closes
  proof obligations when the entire region costs at least the
  incumbent, otherwise descending to specific keys. An unknown prefix
  starts at zero. Every potentially improving leaf is returned. The
  initial queue covers all keys. In this run no unpriced key was excluded.
* The driver visits the fewest changed bits from the current best first.
  A strict win changes the center of that search. When prefix.c emits the
  budget in irreversible bytes, the driver checks exit 73 and the actual
  byte count. A cut is a lower bound, never a measured final size.
* The compact reader dominates the expanded spelling by 18 bytes at every
  key. Permutations preserve mask table length. Both reader sizes include
  all code, constants and ELF overhead. The host and loader share the rate.
* The audit regenerates the Lean menu, checks the visit order and stopping
  budgets, binds the selected hash to its native receipt and generates a
  kernel-checked theorem for the observed bounds. It assumes the measured
  charges and cuts are sound and the winner attains its recorded charge.
  The native compiler, arithmetic coder and Linux execution are outside
  Lean. A tie is possible. The zero gap concerns this grammar alone.

## Results

| Key | Rate in trillionths | Swap bits | Packed bytes | Complete bytes |
|---:|---:|---:|---:|---:|
| 0 | 115 | 0 | 14419 | 569449 |
| 16 | 115 | 1 | 14418 | 569448 |
| 80 | 115 | 5 | 14416 | 569446 |
| 87 | 107 | 5 | 14415 | 569445 |

The other 124 keys reached their cut. Every total includes 493661 main
bytes and 61369 fixed bytes (42267 GEO less 4800 shared bytes, 4573 side,
18253 raster less four zero-fill bytes and 1080 loader bytes). No recipe
or proof travels separately. The loader reconstructs the exact same
inner executable. Standalone output matched all 3141622 original bytes.

| Run | CPU seconds | Wall seconds |
|---|---:|---:|
| Search including control, compilation, caps and handoffs |148.931|186.553|
| Winning standalone replay |1369.122|1408.820|
| Separate seed replay killed by signal 9 |1500.082|1597.812|
| Final offline audit |16.847|16.671|

The runs overlapped. Peak child RSS reported for the winning replay was
777628 KiB. The search used the full menu before the equivalent initial
zero-bound traversal was wired into the CLI. The final audit checks
that traversal against every recorded key. The CLI reports fresh audit
costs separately. Measurements exclude original seed production,
exploratory setup, development checks, packaging and CI. A preliminary
layout check caught an incorrect 15-byte estimate before the timed search.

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

## Universe mass and missing evidence

From the repository root, with Lean 4.19 on PATH, run

```sh
python3 -m optimization.x86 universe-mass --cuts 122 --lean-out Open.lean
python3 -m optimization.x86 universe-mass --lean-out Closed.lean
python3 -m unittest research.shortest_x86.recipe_proof.test_mass
```

The command rechecks the archived schedule, bounds and native receipt.
It does not execute the private image. Keep all four completed builds and
use --cuts N to retain only the first N of 124 early stops. Missing floors
revert to zero. The generated Lean statement assumes the retained lower
bounds and (for a minimum) the attained packed price. It covers every
finite expression in Recursive.charge, including arbitrarily deep edits.
The 555030 fixed bytes and the target are shared across this universe.
No claim covers unrelated programs or proves native x86 semantics.

Two distributions answer different questions.

* Syntax. Use 00 for seed, 01 for expansion, 10 for ordered composition,
  and 11 followed by a three-bit index for a flip (index 7 reserved).
  Each constructor is followed by its children in order. Starting from
  seed at depth zero, pool disjoint spellings by XOR key and reader flag.
  The recurrence counts each ordered pair once. --depth 0..8 controls
  only the scheduling prior. Unassigned slots include reserved paths and
  deeper trees. A zero weight never removes an obligation. Lean checks
  aggregate capacity. Python computes the grouped convolution and tests
  it against independent enumeration through depth two.
* Executable cost. Each compact key receives a distinct fixed seven-bit
  tag followed by its unique image for this fixed target and model.
  This analytical prefix code has one word per tag. The tag cancels in
  ratios and is not shipped. Reader dominance removes expanded variants
  from the minimum proof. The identical semantic key is counted once
  regardless of syntax. residual_upper_pow2 gives multiplicities by
  exponent e for the sum of 2^e over unpriced compact keys, relative
  to the incumbent. Each e is eight times the incumbent minus floor
  difference in bytes. These are upper bounds, not attained probabilities.

One byte cheaper means at least 256 incumbent units. For a second,
conservative decision test on **all** 128 keys, cap each contribution
at 256 and round positive fractions up to one. This preserves detection
of a single cheaper key. The capped sum need not upper-bound the uncapped
sum. The check is equivalent to covering every key with a sufficient
floor here. It does not create new semantic lower bounds.

With 122 cuts, the score is 638. Keys 40 and 41 require packed floors
of 14415 bytes. Lean proves any improvement must fall in that list and
generates the remaining sufficient hypotheses. All 124 cuts give 128,
strictly below 256, closing the archived 569445-byte result at key 87.
Unpriced ties can still exist.

### Unpriced alternative family

```sh
python3 -m optimization.x86 universe-mass --alu-prefix PRIVATE_INNER_ELF --lean-out Combined.lean
```

This opts into a separate family alongside the 128 compact arithmetic settings.
It replaces the packed prefix with any WideALU.Produces program emitting
the raw first 32712 bytes of the pinned inner ELF. The 553954 remaining
bytes are carried verbatim, allowing the same four implicit trailing zeros.
The code and tail occupy disjoint storage. Loader and header charges can
be any nonnegative amount. No candidate in this family is built or timed.

The audit checks the private inner digest, discovers conflicting successors
at offsets 5 and 6 and instantiates collisionFloor for every fuel below
2^64. Thus code costs at least 32715 bytes and total cost is at least
586665, exceeding 569445 by 17220. A missing contradiction or insufficient
floor keeps the alternative open. Numeric evidence is checked against
the private bytes in Python, while Lean checks the conditional bound.
The syntax weights and residual histogram still describe only the original
recipe tree. This cut cannot close missing arithmetic settings or exclude
other ways of reconstructing the inner image.

### Stateful prefix alternative

```sh
python3 -m optimization.x86 universe-mass --state-prefix PRIVATE_INNER_ELF --lean-out State.lean
```

This also accepts --alu-prefix alongside --state-prefix. The stateful
alternative uses Stateful.Produces with both AL and DL live, fixed
read-only data and local compare/branch instructions. The direct raw
prefix and disjoint tail accounting is identical to the AL-only alternative.

The scanner groups equal emitted bytes by their subsequent windows.
After a fixed emitted AL, only 256 DL values remain. For a deterministic
kernel, the same register pair cannot produce different fixed-width
continuations. A certificate supplies 257 distinct windows for one byte.
Python checks their occurrence in the digest-pinned prefix. Lean checks
distinctness and the resulting conditional size bound. If the scanner's
bounded set of widths and positions misses a contradiction the family
stays open. Individual arithmetic-reader keys still need their own
evidence. Keep the generated Lean file private because it includes
observations from the inner image.

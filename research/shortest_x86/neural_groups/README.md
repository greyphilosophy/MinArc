# Grouping the 569,579-byte neural checkpoint

The cross4096 teacher, vocabulary, dictionary, file order and neural updates
stay fixed. Online forecasts depend on past bytes, so arbitrarily permuting
input blocks would invalidate the cached forecasts. This experiment instead
routes coded decisions to separate arithmetic streams. A reader reconstructs
the original order by computing each route before reading the outcome.
The opt-in command leaves all existing decoders and the default optimizer alone.

## Family

For a predicted one probability (2p+1)/65536, integer p ranges from 0
through 32767. Group by the top two bits of min(p,32767-p) within its
14-bit range. These four confidence bands are known to the decoder before
it reads the bit. Band zero always belongs to stream zero. Masks 2, 4, 6,
8, 10, 12 and 14 exhaust the seven unordered nontrivial bipartitions.
We fix stream orientation, physical concatenation order and column layout.
We do not claim that swapping the labels leaves executable bytes constant.

Each partition has three alternatives.

* Split the streams with the original probabilities.
* Keep one stream and learn separate signed calibration errors for the two groups.
* Do both.

The other two entries are the original checkpoint and one pooled error
state. In the adaptive variants an observed one shifts the estimated odds
toward one for a similar future forecast. Mirroring about the midpoint
shares overconfidence and underconfidence evidence across both polarities.
The state saturates, its update uses observed outcomes only, and neither
it nor the stream routing changes the frozen teacher. The 8,064 structurally
implied bits still update the teacher but consume no arithmetic decisions.
Of 18,022,496 teacher decisions, 18,014,432 are coded.

## What the proofs establish

1. Grouping.lean proves that a permutation of already assigned outcome
   masses preserves the likelihood numerator. Equality of denominators
   follows from equal length. Integer interval rounding and termination
   can still change the byte count.
2. The same file constructs a case in which sharing history increases the
   mass assigned to the next one from 24577 to 24579 over 65536. The example
   uses 32 prior ones at p=4096 and a subsequent forecast at p=12288.
   It establishes sensitivity, not a universal gain.
3. Payload savings must strictly exceed any increase in packed bytes.
   Ties retain the previous executable. Every total includes 61,369 fixed
   bytes, the complete main stream(s) and the packed region. Fixed bytes
   are 37,467 geo bytes, 4,573 side bytes, 18,249 raster bytes and 1,080
   loader bytes. Four final zeros are supplied by the kernel. The packed
   region also includes the first 4,800 geo bytes. All stream offsets,
   masks, state initialization code and inverse routing are in the linked
   reader. There is no external map or model.
4. Floor.lean and CheckScan.lean give a pre-encoding bound. A second
   insufficiency test stops the existing prefix packer once its committed
   bytes plus fixed and main bytes reach the incumbent. The benchmark
   finishes every stopped alternative in a separate audit pass. Its timing
   includes this duplicate work.
5. Grouping.lean proves that the finite minimizer attains its bound.
   Prices.lean enumerates the 23 plan IDs and checks every measured price.
   The arithmetic comparison uses measured lengths. The C++ implementation,
   generated machine code, execution environment and input extraction are
   outside Lean's semantics.

## Why the main stream cannot shrink for fixed forecasts

Let F = 2^30. After renormalization the inclusive interval has width W
at least F. A decision with odd mass numerator m leaves width at most
W m / 65536 + 1 before renormalization. Its width ratio is therefore at
most (16384 m + 1) / F. Multiplying these upper bounds is independent of
order. Each renormalization shift doubles the width and costs one bit,
including deferred E3 bits. The initial width is 4F and final width is
at least F. Two termination bits per independent stream cover the factor
of four, and byte padding can only increase cost. Multiplying the separate
stream inequalities covers any number of lanes.

The scan rounds upward at each step. On this trace it bounds the product
by 3601420975 / 2^3950119, hence the streams require at least
ceil((3950119 - 32)/8) = **493,761 bytes**. This equals the original main
stream length. A fixed-forecast candidate needs a packed region of at most
14,448 bytes even to have a chance of improving the total. This test does
not assume that a different compiled reader must be larger. It does not
apply when calibration, a different data order or a different predictor
changes the assigned probabilities, or to a different coder.

## Reproduction

Use Linux x86-64, GCC 14.2, binutils, Python 3 and the repository Lean
toolchain. First reproduce the [vocabulary checkpoint](../vocabulary/README.md)
using its private inputs. Supply the resulting cross4096 subdirectory, with
both winner.run and forecast present. inputs.sha256 pins the private
checkpoint and build inputs. Use new directories for generated files.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" neural-groups bench NEW_DIR BUILD/cross4096
python3 "$cli" neural-groups screen SCREEN_DIR BUILD/cross4096
python3 "$cli" neural-groups native NEW_DIR CALGARY
python3 "$cli" neural-groups audit
bash research/shortest_x86/neural_groups/check.sh
python3 -m unittest research.shortest_x86.neural_groups.test_groups
```

The bench mode checks all 23 prices. The screen mode stops losing builds
without requiring an exact losing price. Native mode accepts only the
pinned images in the receipts. For an optional independent Lean scan of
the private masses, set WORK to the absolute path of NEW_DIR and run
from the repository root.

```sh
cd research/shortest_x86/neural_groups
g++ -O3 -I "$WORK" masses.cpp -o "$WORK/masses"
"$WORK/masses" < "$WORK/forecast" > "$WORK/masses.bin"
export LEAN_PATH="$WORK"
lean -o "$WORK/Grouping.olean" Grouping.lean
lean -o "$WORK/Floor.olean" Floor.lean
lean --run CheckScan.lean "$WORK/masses.bin"
```

No corpus, raw forecasts, mass stream, executable or user-specific path
belongs in the published evidence.

## Measurements and review

Both builds reproduced all 23 SHA-256 digests. All 23 candidates reached
the prefix cutoff, including the control which tied. The complete audit
found no rejected improvement. These are in-sample results. The best
member of each subset is shown below.

| Plan | Mask | Main | Packed | Fixed | Total |
|---|---:|---:|---:|---:|---:|
| Original | 0 | 493761 | 14449 | 61369 | 569579 |
| Pooled calibration | 0 | 493763 | 14553 | 61369 | 569685 |
| Two streams | 2 or 4 | 493762 | 14559 | 61369 | 569690 |
| Group calibration | 2 or 10 | 493762 | 14567 | 61369 | 569698 |
| Two streams and group calibration | 4 | 493762 | 14659 | 61369 | 569790 |

The first measurement in [results.json](results.json) matches the
[existing native receipt](../vocabulary/native.json) by executable hash.
The 23 entries in [replay.json](replay.json) use **cached** forecasts.
Each test recovers the inner image, rebuilds it from source and checks
identity before replacing the neural teacher with its recorded predictions.
The checker tests the predicted file index and every decoded outcome,
including implied outcomes. The final independent geo and pic decoders
run on the first replay. Subsequent runs check unchanged packet regions
and dispatch code and fill those two untouched output spans with that
verified result. Every reconstructed byte was compared against the
manifest-verified 14 files. The cached tests do not certify standalone
execution of the 22 alternatives.

```sh
python3 -m research.shortest_x86.neural_groups.replay REPLAY_DIR NEW_DIR CALGARY
```

CPU seconds sum parent CPU, child user and child system time. The full
benchmark includes setup, compilation, recompression, termination,
independent arithmetic decoding, both cutoff and uncapped passes, linking
and checking each loader's recovered image. The C++ scan used 0.494 CPU
seconds inside the benchmark. Of 183.678 CPU seconds in the candidate
loop, 126.341 were spent through cutoff. This split excludes setup and
is not a comparison against a one-pass uncapped search.

| Metered work | CPU seconds |
|---|---:|
| Final benchmark, including setup | 186.013 |
| Cached full reconstruction checks | 448.343 |
| Initial full build | 218.852 |
| Initial C++ floor scan | 1.814 |
| First cached baseline check | 189.062 |
| Independent Lean scan with mass extraction | 132.659 |

The final benchmark ran for 331.132 wall seconds, with peak process RSS
88,292 KiB. Cached checking took 569.343 wall seconds and peaked at
252,028 KiB. Runs overlap on a shared host. The Lean scan reproduced the
C++ mantissa and exponent from the private mass file. The C++ extraction
of implied outcomes is shared. The 23 size entries and the input hash
checks are separate from the universal theorems.

The stage ledger excludes inherited model development, checkpoint and
forecast creation, the historical replay, exploratory rate probes, tests,
CI and development. An exploratory cached replay stopped partway through
its second case when the shared-output checker replaced it. The first
case is included above, the partial second case had no final CPU receipt.
These are measured incremental costs, not a cold training budget.

[ledger.json](ledger.json) records all four fresh native attempts. Three
ran the unchanged winner and one ran the two-stream adaptive variant with
mask 2. All four received SIGKILL before any output. These attempts used
2,011.134 CPU seconds, bringing the measured total to **3,187.877 CPU
seconds**. The final solo retry started with 2,454,156 KiB available and
peaked at 633,884 KiB RSS. The host-wide OOM counter rose from 73 to 77
during that attempt. This does not identify any specific kernel victim.

The evidence for standalone reconstruction is the prior successful
[native receipt](../vocabulary/native.json) for the identical executable.
Both the independently rebuilt control and the retained winner have
SHA-256 `890a64362b1ccd19ab3d6341a4e75b4f43386a9ee9835e7627648bc82bfba1bb`.
The manifest-checked concatenation of all 14 current files has SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`,
matching that receipt's 3,141,622-byte output. The historical run used
1,440.218 CPU seconds, 1,534.465 wall seconds and 777,884 KiB peak RSS.
This historical cost is excluded from the new benchmark. There was no
fresh successful standalone run. The alternatives all cost more than the
verified incumbent even before considering whether they run correctly.

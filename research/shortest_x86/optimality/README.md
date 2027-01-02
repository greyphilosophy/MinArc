# Compression optimality witnesses

Run `python -m optimization.x86 optimality search FILE` for a fresh six-reader
comparison on an arbitrary nonempty input smaller than 2 GiB. The baseline
is the base probe. The result outside the menu remains unknown.

Run `python -m optimization.x86 optimality` for the checked-in comparison.
[Results](results.md) lists every price in bytes. The optimizer minimizes
the entire Linux x86-64 ELF separately for each target. Selection is at
build time. No external selector, library, length, model or dictionary
is needed for the new probes. The output is raw bytes in manifest order.
File names and a filesystem extractor are outside this contract.

The [split](../split/README.md) individual readers total 1,713,712 bytes.
Choosing independently reduces that to 1,059,448. The two books retain
the split control. Even this selection costs much more than sharing one
decoder. Do not subtract individual wins from the joint archive.

The joint control is [long20 variant 43](../shared_prediction/README.md)
at 569,084 bytes. The private reuse mask 3 candidate has the same
492,914-byte arithmetic size and 61,369 fixed bytes. Its packed region
is 14,790 instead of 14,801 bytes. It reuses the prefix and baseline.
This is a comparison to the named control, not an independent discovery
of that candidate. No production default changes.

## What each witness means

* Residual predictability splits the base model by the preceding bit
  prediction mistake. It saves 448 bytes on obj2 and 4,432 jointly
  relative to base, losing to longer context in both cases.
* Conditional dependence compares the next low bit given the previous
  low bit. The two empirical rates differ in all 15 tables. The context
  reader also extends the previous eight bits to fourteen.
* Calibration checks signed forecast error and tests a stronger symmetric
  count prior. The prior never wins. A nonzero error is sample evidence.
* Gradient uses the negative sum of scaled residuals for a common logit
  intercept. The two final columns give changes in ideal bytes at
  −1/256 and +1/256, with the event sequence frozen. Both hurt overall.
* Excess implementation cost emerges when the stream grows and the
  complete ELF shrinks. For example news spends 165,680 total versus
  165,984 despite the split reader's 84,605-byte cold arithmetic stream.
* Representation tests reversible modulo-256 byte differences. They
  lose against base on every input.
* Redundant computation compares the two joint implementations.
  Semantic sharing requires identical operands and preserved updates.
* Learning halves both counts when either reaches 32 instead of 4096.
  This helps geo and obj1 enough to win. Every update affects the suffix.
* Architecture uses the unequal conditional rates as a counterexample
  for a head merging the two states. It says nothing about whether the
  full neural reader merges them or whether the dependence generalizes.
* Partition compares the manifest concatenation with independent ELFs.
  No exhaustive search of permutations is implied.

The trace covers 18,014,432 coded neural decisions, excluding 8,064
implied obj2 bits. Geo and pic are separate codecs. Trace residuals
are sums of 65536 times outcome minus the odd probability numerator.
After miss and after hit split the same sum by the preceding coded
decision, initially a hit. These are warm joint contributions.
The low-bit tables include every file, with boundary pairs in all.

Witness.lean proves conditional implications. Results.lean checks exact
integer inequalities, table contrasts, residual sums and attained minima
over the listed prices. Measurements, trace extraction, floating-point
scores and executable recovery are empirical. Each ledger pair is
[complete ELF, arithmetic stream]. There is no general lower bound here.
An incumbent win leaves improvement outside this menu undetermined.

## Reproduction

Use GCC 14.2, x86-64 Linux and Lean 4.19. From the repository root run

```sh
python -m unittest research.shortest_x86.optimality.test_optimality
lean research/shortest_x86/optimality/Witness.lean
lean research/shortest_x86/optimality/Results.lean
python -m optimization.x86 optimality CAL JOINT_ELF FORECAST_DIRECTORY
```

Use trusted private build outputs only. CAL contains the manifest files.
Supply reuse mask 3 from shared_prediction, and the single-bank directory
with forecast and fork.h from the split build. The command checks pinned
digests, builds and verifies 90 probes with empty working directories,
replays long20 and checks the ledger. The inherited split and joint
control prices are historical inputs. Keep executables and traces local.

## Neural architecture screening before training

Run these from the repository root. All targets are complete byte counts.

```sh
python -m optimization.x86 optimality neural CAL/book1 --target 262216 --history 8
python -m optimization.x86 optimality neural CAL/book1 --target 262216 --history 9
python -m optimization.x86 optimality neural CAL/book1 --target 262216 --epoch 4096
python -m optimization.x86 optimality neural CAL/book1 --target 262216 --adaptive --cap 128
python -m unittest research.shortest_x86.optimality.test_neural
lean research/shortest_x86/optimality/Neural.lean
```

This screen assumes one raw MSB-first binary stream using the inclusive
U32 coder in research/dynamics_interval.h. The default network is a
deterministic function of bit phase and the previous H bits (zero padded).
Weights stay fixed within each epoch. History crosses epoch boundaries.
Choose --adaptive for recurrence, richer features, external routing or
per-bit updates. This disables all input collisions. Neither mode covers
implied bits, transforms, multiple streams or another coder. In particular
the specialized Calgary incumbent is a comparison target outside this family.

For a cell containing a zeros and b ones, pair min(a,b) opposite labels.
The inclusive split at odd Q16 numerator p bounds child width fractions
by (p+1)/65536 and (65537-p)/65536. Their product is at most
(32769/65536)^2. Each disjoint pair therefore forces at least 2047/1024
bits after rounding slack. Multiplying widths cancels intermediate ranges.
The final interval spans at least a quarter of the starting width, and
the two termination bits pay for that factor of four. Pending shifts count
once. Round up to bytes only after summing all charges.

The optional head model bounds the absolute deviation from 32768 in Q16
by bias + width × cap. Cap bounds one hidden unit's absolute contribution
after scaling. Bias covers the intercept, bypasses and rounding. Supply
only verified upper bounds, including after training. This is a linear
readout envelope, not an inference from the number of neurons alone.
A saturated envelope gives zero single-event charge. Otherwise integer
powers give a per-event rate in 1/1024 bits. Use the stronger of two
single rates and the pair rate on paired events. --overhead adds only
unavoidable, disjoint bytes. The default zero favors the candidate.
A floor at least equal to the target rules out a strict improvement.
An unknown verdict leaves training worthwhile to investigate.

| Input and assumptions | Opposite pairs | Stream floor | Target |
|---|---:|---:|---:|
| book1, H=8, fixed | 1,065,526 | 266,252 | 262,216 |
| book1, H=9, fixed | 1,014,344 | 253,463 | 262,216 |
| book1, H=8, 4096-byte epochs | 1,043,527 | 260,755 | 262,216 |
| book1, adaptive, width 128, cap 128, bias 0 | unused | 318,320 | 262,216 |
| Calgary in manifest order, H=8, fixed | 4,547,322 | 1,136,276 | 569,073 |

Neural.lean proves the local interval inequalities, multiplicative
composition, paired and clipped rates, stream rounding and pruning
implication. Cell counts and the correspondence between a proposed
network and these hypotheses are external inputs. The Lean proofs do
not verify the Python counter or compiled reader. The cap example is
a hypothetical design constraint. No weights were trained in this screen.

## Recurrent capacity and speed

Run `python -m optimization.x86 optimality recurrent` to screen against
the [champion measurements](recurrent.json). The reference is reuse mask
3, 569,073 complete bytes and 492,914 neural arithmetic bytes. Each
test has its own objective. Do not add the minima or use a failed
exact-replay test to reject a candidate for compression.

| Objective | Necessary capacity | Qualification |
|---|---:|---|
| Match the neural stream budget | 12 states, at least 4 bits | deterministic bit transducer, no external inputs |
| Reproduce the pre-long20 forecasts | 2,105,634 states, at least 22 bits | includes all predictive memory |
| Reproduce binary state snapshots | 2,252,812 codes, at least 22 bits | keys use just the first two float bit patterns |
| Preserve the linear score probes | 64 dimensions | no bypass, exact dyadic dot products |
| Track every tested head update | rank 8 per byte | change in the whole readout, including rounding |

### Stream budget

Use the first 501,499 complete 32-bit blocks before obj2, ignoring the
remaining bits to favor the candidate. There are 99,478 distinct words.
The input is the fixed transformed neural bit sequence, with the same
arithmetic coding contract as above. The predictor maps its state to a
probability and updates from that state and the decoded bit. All context,
position, counters and learned weights must be counted if they affect
those functions. Other streams, arbitrary preprocessing, external clocks
and access to uncounted decoded history invalidate this screen.

From one starting state, sum the upper contraction numerators over the
whole depth-32 tree. Each split multiplies the sum by 65,538 at denominator
65,536. For S states the number of distinct words with some upper fraction
strictly above 2^(-k) is at most

```
floor((S * 65538^32 * 2^k - 1) / 65536^32).
```

Give those discounts to the most frequent words. Every other occurrence
pays for level k. Sum the tails for k from 1 through 32. The levels for
one word are nested, so the number of paid levels lower bounds its bits.
The U32 interval product and two finish bits justify rounding once at
the end. With 11 states the floor is 493,339 bytes. With 12 it drops to
485,239. Sufficiency at 12 remains unknown. This bound concerns the
neural stream and leaves the unrestricted archive minimum open.

### Exact forecasts and recurrent component

Replay the 18,022,496 pre-filter events, including implied decisions,
in byte groups. Two starts are distinguishable if identical intervening
outcomes lead to different forecasts. At each depth sum disjoint forecast
groups. Within a common forecast take the larger child for outcome zero
or one, preserving a common input for the next test. This constructs a
pairwise distinguishable set. Given b bits per coordinate and s auxiliary
bits, at least ceil(max(0,22-s)/b) coordinates are necessary for this test.
The champion already has substantial auxiliary memory.

Separately replay the pinned Expert::observe path using the actual node
prefix, inner product, power transform and labels. Skip the vocabulary
update, which writes separate tables. The retrieval, mixer and vocabulary
scores do not feed this recurrent gradient. No complete executable is
built here. Store the first 64 post-byte recurrent vectors as rows of H.
At each checkpoint collect the 256 output rows W. The test queries
H W-transpose in exact arithmetic on the stored binary32 values. These
are counterfactual probes, not a claim that the live rounded decoder
evaluated every cross product. They can include states from later bytes.

Reduce dyadic values modulo 65,537, where powers of two are invertible.
A nonzero minor certifies a nonzero rational and real minor. A zero
residue alone cannot establish a real upper bound. H has full column
rank 64, so multiplication by H preserves the ranks of W-transpose
and its changes. A width-w linear head contributes at most w outer
products. Extra independent linear paths count separately. A nonlinear
replacement or approximate fit is outside this test.

| Byte update | Head rank lower bound | Change since previous listed checkpoint |
|---|---:|---:|
| 1 | 0 | 0 |
| 2 | 1 | 1 |
| 4 | 7 | 6 |
| 8 | 16 | 11 |
| 16 | 22 | 18 |
| 32 | 37 | 30 |
| 64 | 55 | 49 |
| 128 | 64 | 58 |
| 256 | 64 | 63 |
| 512 | 64 | 64 |
| 1024 | 64 | 64 |
| 2,252,812 | 64 | 64 |

Speed is the number of independent rank-one changes available per byte.
The ninth update reaches rank eight. At most eight prefix rows change
per byte in this reader, so the peak is tight. This does not determine
a scalar learning rate or imply that all directions improve compression.

### Reproduce

```sh
python -m optimization.x86 optimality recurrent --bits 8 --side 0 --bypass 0 --widths 32 48 64 --speeds 1 4 8
python -m optimization.x86 optimality recurrent --replay MASK3
python -m unittest research.shortest_x86.optimality.test_recurrent
lean research/shortest_x86/optimality/Recurrent.lean
```

MASK3 is a trusted private build directory containing forecast,
adaptive_expert.h and backoff.h. Replay checks input digests and the
snapshot digest and recomputes the ledger. Lean checks capacity, update
budgets, tree mass, discount inequalities, composition and numerical
implications. Matrix ranks, counts, component replay and correspondence
to the implementation are external evidence. The CLI reports separate
exclusions for exact behavior, linear scores and full head updates.

## Predictive information at width 64

Run `python -m optimization.x86 optimality width` to check the [width
ledger](width.json) and display [the full sweep](width.md). The question
is how many bits width 64 leaves recoverable by these specific expansions.
The answer is relative to this input, initialization, update schedule and
reader family. A rank of 64 alone supplies no lower bound on that gain.

Use the shared-prediction variant 43 with the two reuse edits (mask 3).
The baseline reproduces the 569,073-byte executable. All plans retain
the same teacher signals, preprocessing, optimizer constants, geo and pic
streams, side information, long20 correction and packing procedure.
Numeric plans change the shared dimension, including vocabulary vectors
and retrieval queries. Plans beginning with r expand only recurrent state,
its input tables and its prediction head. Auxiliary heads use the first
64 coordinates, whose trajectories can change because the recurrent
prediction error changes. All weights start cold and learn causally.
This is a width intervention without retuning.

For each plan sum negative log2 of the realized conditional probabilities
after long20. Skip 8,064 implied bits while still updating history. The
difference from the control measures realized predictive regret on the
same 18,014,432 coded events. Report both help and damage on individual
events. The largest nonnegative saving over a single fixed plan is the
recoverable information in this menu. The optimistic per-file comparison
allows a different frozen trajectory for each file. Neither comparison
constructs a free online switch.

Q24 prices use the exact odd numerator over 65,536. The table builder
normalizes its reciprocal, brackets the mantissa with 96 fractional bits
and extracts 24 binary digits by squaring with outward rounding. A
threshold straddle aborts the run. Each total is short by less than one
tick per coded event, so the error of a signed difference is less than
18,014,432 / (8 × 2^24) bytes. Width.lean proves the bracket updates,
multiplicative likelihood comparison, regret accounting, selector bound
and exact break-even test. WidthGrid.lean checks the measured integer
accounting and attained minima. The forecasts, Q24 computation, code
sizes and native execution remain empirical inputs.

The optimizer ranks complete ELF sizes. A stream reduction must strictly
exceed the packed-size increase. The constant 61,369 includes all fixed
bytes. The build fixes width in code, so no extra selector is needed.
BSS is zero-initialized storage from GNU size on the inner image and
is reported separately from transmitted bytes. No speed benefit is
attributed to any change.

### Reproduction

Use GCC 14.2 and GNU binutils on x86-64 Linux with the same trusted
569,173-byte seed and expanded SIGNALS as shared_prediction. Use a new
private directory. The default serial replay can take hours. Increase
--jobs only when enough memory is available for simultaneous learners.

```sh
python -m optimization.x86 optimality width --replay WORK SEED SIGNALS
python -m unittest research.shortest_x86.optimality.test_width
lean research/shortest_x86/optimality/Width.lean
lean research/shortest_x86/optimality/WidthGrid.lean
```

Each trace goes through arithmetic encoding and a complete decision
round trip. The packer checks its handoff to the inner reader. The replay
runs the smallest ELF separately, checking all 14 manifest files. Keep
forecasts, executable images and corpus material private.

## Independent recurrent, vocabulary and retrieval widths

Use `python -m optimization.x86 optimality axes --plans` to inspect the
13 configurations. R denotes the recurrent width, V the vocabulary
embedding width, and T the retrieval query width. Only the first V and
T recurrent coordinates feed each auxiliary head. Each head uses its
own loop bounds, storage and normalization. The update rates, vocabulary
slot count, retrieval capacity and packing procedure stay fixed.

The grid includes all combinations of R in {64, 96} and V and T in
{32, 64, 96} with V and T at most R. The three overlapping configurations
must reproduce the full width ledger rows from the previous sweep.
The command compares complete self-extracting files, including all fixed
costs. Each shape is compiled into its own reader, with no runtime selector.

Within each four-way comparison, start at the lower V and T. Measure
the change from V alone and T alone. The interaction is the remaining
change when both increase together. This also holds separately for
stream and packed bytes. The interaction can include compiler effects.

Use the same private inputs as the width sweep. The replay command
creates a fresh WORK directory and checks standalone recovery of the
minimum against the 14-file manifest.

```sh
python -m optimization.x86 optimality axes --replay WORK SEED SIGNALS
python -m unittest research.shortest_x86.optimality.test_axes
```

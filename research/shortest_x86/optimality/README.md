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

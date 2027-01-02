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

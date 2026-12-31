# Sampled Walsh features for the Calgary self-extractor

The MinArc research command repacks the complete x86-64 Calgary specialist.
Its starting point is the 572,864-byte stream-synthesis checkpoint. All
components after the reader and seismic headers stay fixed. The output is
the byte concatenation of the fourteen files in research/calgary.sha256
order. Filename storage is outside this objective.

## Result

The minimum is **572,849 bytes**. The next entry is 572,850. The winning
candidate is row 37, with zero-based key (0, 12, 1). Its predictor uses
the history mask 0xd80000 at slot 14 and a learning rate of 9e-11.
The mask selects four bits of the byte three positions back. The encoder
chooses this mask by sampling a squared Walsh coefficient norm. The reader
uses the joint masked value, without computing a parity or loading a model
from disk. All fitted choices are in the program. Neither rank-one filter
earned back the instructions needed to reverse it.

| Measured ELF contents | Control | Selected | Change |
|---|---:|---:|---:|
| ELF header and three program headers | 232 | 232 | 0 |
| Outer loader instructions | 707 | 704 | −3 |
| Name and numerical constants | 50 | 50 | 0 |
| Mask encoding, including delimiters | 105 | 100 | −5 |
| Packed 24,744-byte inner reader and 4,800 bytes of seismic headers | 12,951 | 12,944 | −7 |
| Seismic samples | 37,781 | 37,781 | 0 |
| Main arithmetic stream | 497,061 | 497,061 | 0 |
| Side stream | 5,702 | 5,702 | 0 |
| Picture stream | 18,275 | 18,275 | 0 |
| **Complete file** | **572,864** | **572,849** | **−15** |

One controlled sequence isolates the gains. Switching just the outer
instructions saves three bytes. Changing the rate next saves three more.
Replacing the history mask at that rate saves nine, comprising five in
the mask encoding and four in the packed reader. All 126 alternatives
reuse exactly 558,819 bytes of the original file. The inner learner and
its arithmetic decisions are unchanged.

| Restriction within the measured grid | Best complete bytes |
|---|---:|
| Original feature, compact loader, any rate | 572,858 |
| Peak-energy masked feature | 572,861 |
| Sampled masked feature | 572,849 |
| Explicit Walsh parity | 572,874 |
| Rank-one residual, anchor 56 | 572,891 |
| Rank-one residual, anchor 57 | 572,892 |

## Finite universe and five extensions

* **Sample and query.** For each lag 1, 2 or 3, accumulate eight signed
  next-bit histograms indexed by a preceding byte. The Walsh transform
  gives a 256 by 8 integer matrix. Ignore DC and 0x42 (the mask delimiter).
  Build an integer CDF from the remaining 254 row squared norms, then take
  the maximum and one seeded draw per lag. The seed is 20261230. Exact
  integer tickets, row masses and total masses are recorded. The seed is
  used only for search. The table takes linear preprocessing. Access is
  constant time per entry and binary search for sampling.
* **Reversible low rank.** Treat the header as 192 rows of 25 bytes.
  For each anchor and pivot (56, 1) or (57, 11), let u select later rows
  matching the anchor's pivot. Let v be the anchor with the pivot zeroed.
  Subtract the outer product u vᵀ modulo 256, encoding the full residual.
  The unchanged anchor and pivot column reconstruct both factors.
  The unmodified representation is the third choice. These two proposals
  were chosen after inspecting the header, so the result is in-sample.
* **Tensor equivalence.** A parity sign is the product of the eight
  single-bit signs. The rank-one tensor has seven internal cuts, two signs
  on the internal bond and two evaluation orders. All 28 contractions
  map to one parity instruction sequence for a given mask. Check every
  possible input byte against each plan. Distinct masks stay distinct.
* **Spectral predictors.** The build runs integer Walsh butterflies.
  Each of the six proposed masks can index either a joint pattern or its
  Walsh sign. Only past bytes and the transmitted choice reach the reader.
  The other two options are the original mask and the zero mask.
* **Certified reduction.** Only equivalent contractions are shared.
  Three header options times fourteen features times three rates produce
  126 measured files. The equivalent tensor schedules expand to
  3 × (8 + 6 × 28) × 3 = 1,584 syntactic choices. These are aliases,
  not 1,584 independent experiments. No sampling score excludes an
  unmeasured member of the grid. The unchanged checkpoint is entry 126.

The guarantee is a minimum in this seed-specific portfolio. Other draws,
features, ranks, byte orders, decoder designs and x86 programs lie outside
the proof. The experiment supplies no general quantum speedup claim.

## Reproduction

Use Linux x86-64 with POPCNT, memfd_create and execveat. The reference run
uses Python 3.12, GCC 14.2, binutils 2.44 and the repository's Lean 4.19.0.
Use the original fourteen files and MinArc-Calgary-572864.run, whose SHA-256
is d54df57ec446c2dd59f9fcd9e530528326b1360ed108ca4544175169a067c36d.
No external data files or decoder are needed after construction. Run trusted
code only. From research/shortest_x86, with a fresh result directory, use

```sh
python3 -m unittest dequant.test_dequant dequant.test_certificate
python3 frontier_cli.py dequant /path/to/calgary /path/to/MinArc-Calgary-572864.run /path/to/new-results --jobs 3
```

To recheck the saved measurements and replay the standalone winner, copy
the contents of evidence into a fresh directory, place the winning file
there under the name winner.run and use the same command with
`--verify-existing` and that directory. This mode rebuilds the control,
recomputes proposals and checks the winner. Run the full search to reproduce
every losing measurement. The certificate and receipts are build artifacts
and are excluded from the runtime objective.

## Formalization and trust boundary

[Dequant.lean](Dequant.lean) imports the repository's proofs.SFX and uses
its extension theorem. It gives finite specializations of the
[importance sampling and row Gram identity](https://github.com/the-numerical-proving-ground/lean-computational-mathematics/tree/main/ComputationalMathematics/Algorithms/RandomizedLinearAlgebra/Sampling)
and the [tensor gauge principle](https://github.com/LionSR/TNLean).
Those projects target newer Lean versions. The proofs here use Std and
exact integers, with a rank-one tensor bond and byte-wise modular residual.
No external Mathlib build is needed. The [classical sampling framework](https://arxiv.org/abs/1910.06151)
motivates the proposal mechanism. Neither a general dequantization theorem
nor a truncated SVD optimality theorem is required for this experiment.

A second evaluator contracts the sign matrix with the histograms directly and
compares all 6,096 integer coefficients to the fast Walsh transform. The
[concrete sample certificate](evidence/Samples.lean) checks the three ticket
selections, peak weights, totals and mask positions on all 762 legal weights.
The separate evaluator and certificate run after candidate generation. For
the recorded run, the 28-way tensor equivalence check ran in the audit.
The integrated command also checks it before encoding.

The Lean kernel checks the ticket intervals, zero masses, denominator-cleared
Gram identity, build reads, rank residual and inverse, tensor contractions,
parity, butterfly and causality, grid indices, membership and minimum.
[evidence/Calgary.lean](evidence/Calgary.lean) contains the concrete price
table. Python checks source inputs, bindings and hashes. The loader in
diagnostic mode must reproduce the exact 588,363-byte inner image on every
trial. The actual winner is run separately with an empty environment and
closed input. Lean assumes the price and recovery observations in the
machine-level corollary. It does not verify Python, PRNG uniformity, GCC,
the Linux loader or the executable semantics.

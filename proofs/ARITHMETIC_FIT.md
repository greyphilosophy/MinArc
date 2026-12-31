# Residual discovery and constrained arithmetic fitting

This extends [General's program search](WEIGHT_DISCOVERY.md) with JX01
mode 16. The regional encoder keeps the old offers and tests five new
packets on the ordinary group, for group lengths 32 KiB through 8 MiB
inclusive. Larger groups keep the earlier search. The cap limits the
working trace to 256 MiB. The default chunk is 8 MiB. Rebuild the reader
before decoding a new winner. No stored training set is needed.

## Five connected steps

1. **Residual feature discovery.** Mode 8 continues to learn from its own
   forecast. Cache its 16-bit forecast, a 15-bit causal key and the label
   in a four-byte record per decision. The key joins a confidence bucket,
   context depth, match support, bit position, high three bits of the
   previous byte and prediction sign. The Walsh–Hadamard transform over
   the residual totals scores all 32,767 nonconstant parity features.
   Each coefficient is the negative log-loss gradient at zero for a
   signed logit feature, in scaled natural units. Choose the eight
   largest absolute scores outside the binary span of earlier choices.
   These independent masks define 256 disjoint cells. Greedy selection
   does not establish optimality among all partitions.
2. **Convex fit.** Let q be the causal baseline probability and m an odds
   multiplier. Predict p = qm/(1−q+qm). Each cell gets its own intercept
   θ = ln m on [−ln 2, ln 2]. Its logistic loss has derivative Σ(p−y)
   and curvature Σp(1−p) ≥ 0. The coordinates separate. A 21-step parallel
   bisection in m keeps a bracket containing a constrained optimizer.
   The endpoints are integers in units of 2⁻²⁰. For every score evaluation
   the optimizer rounds each probability down in units of 2⁻²⁴ and adds
   the cell count for an upper enclosure. An ambiguous derivative stops
   narrowing that cell. Empty cells have constant loss. There is a fit
   for the original mode-8 forecast and another for an adapted forecast.
3. **Differentiate through learning.** For the additional causal learner
   start each cell at m = 1, then update m ← clip(m + η(y−p), ½, 2).
   In the smooth fitting model track s = dm/dη. Before clipping the new
   sensitivity is s + y − p − ηp(1−p)s/m. Reset it to zero at saturation.
   Accumulate Σ(p−y)s/m and Fisher curvature Σp(1−p)(s/m)². Four damped
   scoring steps propose a rate in [1,255]/4096. The deployed update uses
   integer truncation and rounded probabilities. The two versions have
   different trajectories. This is a proposal for a single learning rate,
   not a global solution for the learning dynamics. OCX1 and mode 8 are
   held independent of the added layer. Fit the second static table to
   the actual integer learner trajectory, which uses its own error even
   when the final prediction includes that static table.
4. **Sensitivity-aware storage.** Compare a dense table with a sparse
   bitmap and one byte per retained value. Let g and H denote the logit
   gradient and curvature at zero. On the allowed odds range curvature
   is at least H/2. The quadratic lower support therefore bounds the
   possible improvement by g²/H nats, or at most 2g²/H bits. Skip a
   sparse entry if this cannot exceed its 8-bit marginal charge.
   A bitmap costs 32 bytes regardless of the number retained. Empty
   cells use the identity. The remaining proposals compare the two nearby
   grid points by floating-point log gain and also keep the zero option.
5. **Continuous to discrete.** Round the certified bracket outward to
   grid spacing 1/128. When the two grid endpoints are adjacent or equal,
   convexity excludes all more distant weights from improving on both
   for the ideal loss. For wider brackets the midpoint neighbors are
   heuristic. The real packet competition is separate. It prices static
   dense, static sparse, adaptive alone, adaptive with dense, and adaptive
   with sparse, including descriptors, rounding, interval termination and
   padding. Ties keep the earlier offer.

## Certificate boundaries

The score enclosure yields an independent upper bound on the gap to the
best continuous fit. For bracket [l,h], point m and gradient interval
[gL,gU], the tangent inequality and ln(v/u) ≤ (v−u)/u for v ≥ u give a
bound in bits of 2 max(0, gU(m−l), −gL(h−m)) / l. The factor 2 safely
converts nats to bits. The checker sums exact rational bounds across cells
and rounds up to nanobits. This applies to the continuous model before
weight serialization and finite-precision coding.

[Lean](ArithmeticFit.lean) checks the butterfly identity, derivative
enclosure arithmetic, bracket preservation, a supporting-line bound,
the adaptive chain-rule step, causal replay, quantization and sparse
pruning implications, and selection of an attained finite minimum.
The analytic monotonicity and curvature hypotheses, native arithmetic,
feature traces and measured byte lengths are external inputs. The
[independent checker](../research/verify_fit.cpp) recomputes the eight
selected correlations, mask independence, both integer trajectories,
every bracket endpoint sign, score interval and sparse cutoff. The
minimum is over the fully priced packets for this partition, not all
partitions, mask sets, trajectories or possible programs.

## Format and resources

Mode 16 stores one rate byte, one layout byte, and eight little-endian
16-bit masks. Layout 0 has no static table. Layout 1 adds 256 bytes.
Layout 2 adds 32 bitmap bytes followed by occupied values in increasing
cell order. An entry b represents odds multiplier (64+b)/128, with b in
0…192. The decoder learns online from past labels only. It receives no
trace, gradient, histogram or search history.

## Reproduction

Use an empty scratch directory with byte-identical copies of the two
concatenations named Calgary and Canterbury. The instrumented encoder
writes next to its inputs. Run from the repository root on little-endian
Linux with the same compiler and flags. The control can also be reused
from a previous verified run. Python assertions must be enabled.

```sh
bash core/build.sh
d=../fitbench
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -s -DFIT_CAPTURE core/joint.cpp -lz -o "$d/capture"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp research/fit_replay.cpp -lz -o "$d/replay"
g++ -std=c++17 -O2 research/verify_fit.cpp -o "$d/check"
for n in Calgary Canterbury
do
  python3 research/bench_general_experts.py "$d/$n" "$d/$n-old"
  python3 -m research.bench_arithmetic capture "$d" "$n"
  python3 -m research.bench_arithmetic replay "$d" "$n"
done
python3 -m research.check_arithmetic "$d" "$d" > "$d/results.json"
python3 -c 'import sys, pathlib as p; assert p.Path(sys.argv[1]).read_text() in p.Path("proofs/ArithmeticFit.lean").read_text()' "$d/measured.lean"
lean -DwarningAsError=true proofs/ArithmeticFit.lean
python3 -m unittest -v test_arithmetic_fit test_general_weights test_joint_general.Joint.test_cli
```

## Full-corpus results

Each input is a single default 8 MiB chunk. The [receipts](../evidence/arithmetic-fit.json)
include SHA-256 digests, prices, measured resources and verification.
Both public CLI decodes matched the raw concatenations byte for byte.

| Bytes | Calgary | Canterbury |
|---|---:|---:|
| Raw | 3,141,622 | 2,810,784 |
| Best nonregional archive (OCX1) | 635,248 | 336,880 |
| Prior archive including the two mode 15 offers | 622,996 | 329,513 |
| MNA1 and frame | 88 | 88 |
| JX01, spans and group headers | 83 | 57 |
| Numeric | 42,086 | 0 |
| Image | 20,009 | 20,213 |
| Winning ordinary stream including termination | 560,638 | 309,094 |
| Masks, rate and layout | 18 | 18 |
| **Selected archive** | **622,922** | **329,470** |
| **Net reduction** | **74** | **43** |

| Ordinary group including model | Calgary | Canterbury |
|---|---:|---:|
| Prior mode 8 | 560,730 | 309,155 |
| Static dense | 560,854 | 309,287 |
| Static sparse | 560,710 | 309,134 |
| Adaptive only | 560,656 | 309,112 |
| Adaptive and dense | 560,880 | 309,326 |
| Adaptive and sparse | 560,688 | 309,141 |

Rates 4/4096 and 7/4096 won respectively. The independent audit covered
20,202,864 and 18,366,720 decisions. The upper bounds for continuous
static fit error before and after adaptation were 37,373 and 17,251
nanobits on Calgary and 300,371 and 66,578 nanobits on Canterbury.
Of the 512 brackets per corpus, zero and three respectively were too
wide to guarantee adjacent grid endpoints. The winning adaptive-only
packets carry no static grid weights.

| CPU seconds | Calgary | Canterbury |
|---|---:|---:|
| Reused full nonregional competition | 496.779 | 446.338 |
| Regional competition with capture | 468.298 | 372.531 |
| Replay, including mode 8 cross-check and all five fits | 32.464 | 28.085 |
| Framing including prior archive check | 0.203 | 0.566 |
| **Staged encode** | **997.743** | **847.519** |
| **Public decode** | **173.655** | **206.338** |
| External byte comparison | 0.009 | 0.016 |
| Separate bounds checker | 2.926 | 2.797 |
| Audit driver including selector replay | 0.366 | 0.299 |

The control reuses the earlier full --no-joint run and its actual winner.
Losing outer offers are replayed by recorded length. Regional prices
are fresh. The instrumented split adds trace I/O, redundant coding and
framing. Production holds events in memory (32 bytes per ordinary byte,
capped at 256 MiB per group) and calls the same optimizer directly.
The staged sum is not a single fresh CLI timing or evidence of a speedup.
Peak process RSS in KiB for control, regional capture and decode was
274432 / 269868 / 168748 and 274304 / 255268 / 168032 respectively.
Builds, tests, verification and research harness setup are outside the
encoding totals. Rebuilding the two changed production binaries cost
139.501 CPU seconds. The final Lean check cost 12.837 CPU seconds.

These are ordinary archives requiring the updated reader. The stripped
native reader is 60,024 bytes, unchanged in length from the parent.
Including the Python front end and bank module costs 93,248 bytes total
for these archives, giving 716,170 and 422,718 bytes if charged once per
archive. The default reader including restore is 169,760 bytes. The
default installed component set is 719,007 bytes (+8,208 in the encoder).
These sizes exclude the host runtime, system libraries and research
tools. No self-extracting executable was built.

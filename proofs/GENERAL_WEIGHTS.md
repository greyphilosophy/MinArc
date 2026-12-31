# Causal weight descriptions in MinArc General

This search extends [adaptive General](ADAPTIVE_GENERAL.md) on ordinary
groups of at least 32 KiB in a JX01 chunk. It compares the ten recipes
below with the old OCX1 stream on the same untransformed bytes. Earlier
representation, PPM, hybrid, numeric and raster choices remain eligible.
Ties keep the old OCX1 packet when it is already best. No dictionary,
filenames, external weights, training files or corpus boundaries are
needed for the new layer.

## What the decoder receives

The existing group descriptor has a one-byte route, a one-byte prediction
mode and two four-byte lengths. A mode names one generator and learning
rate. All ten descriptions therefore cost exactly one byte each, already
included in the descriptor. The rate is slow for the first mode in a
pair and fast for the second. A rebuilt reader is needed for modes 5–14.
The search minimizes actual terminated arithmetic bytes plus the fixed
description. It does not fit arbitrary dense networks offline or optimize
the size of the installed binary. The code implementing every recipe is
charged separately in the installation comparison.

| Modes | Family | Construction |
|---|---|---|
| 5, 6 | Online table | Learn a context-by-confidence table and a bit-prefix bias. |
| 7, 8 | Procedural | Generate a signed three-tap projection from the context, prefix and confidence. The slow and fast recipes use fixed seeds 104729 and 7919 respectively. |
| 9, 10 | Rank at most two | Learn two coefficients per context. The fixed column basis is a constant and a linear function of confidence. |
| 11, 12 | Recursive sharing | Visit up to three ancestors of the bit prefix including itself, halving the gain at each step. They index the same table. |
| 13, 14 | Hypernetwork | Two clipped linear hidden units take confidence, context depth and match state. Their output generates three context-dependent multipliers on the learned row. |

Each recipe adds two shared kinds of features for signed confidence and
disagreement between OCM1 and OCX1. Parameters are private to each recipe.
Only OCX1 and its teacher are common. The hypernetwork has fixed generator
coefficients and an online output layer. Only the additional correction
in modes 9 and 10 has the rank bound.

The encoder maintains ten zero-initialized arrays of 8,192 signed 32-bit
integers (327,680 bytes) and ten extra coding intervals. A winning mode
needs one 32,768-byte array at decode. State resets at a group boundary.
No learned values are serialized. For each bit, the correction is scaled
by the base probability times its complement. After coding, OCX1 learns
using its own probability, each new layer learns using its own error,
and the observed bit advances every model. The decoder only evaluates
the selected recipe. All calculations in this layer are integer operations.

[Lean](GeneralWeights.lean) checks selector uniqueness, table bounds for
the dense and projected taps, the two-factor identity, recursive depth,
hypernetwork bounds, clipping, weight stability and agreement of single
and parallel recipe updates on the same observations. Its minimum theorem
takes measured stream lengths as inputs. Native features, hash arithmetic,
the compiler and entropy coding are outside the proof. The tests compare
the shared OCX1 stream with the old encoder and force all ten modes through
the separately built reader. They also check bad modes, routes and CRCs.

## Reproduction

Use the raw byte streams and file order from the [#50 benchmark](ADAPTIVE_GENERAL.md).
Directory metadata is outside the test. The two corpora share a picture.
Run from the repository root with fresh output paths.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/GeneralWeights.lean
python3 -m unittest -v test_general_weights test_joint_general
mkdir ../weight-run
for n in Calgary Canterbury; do
    python3 research/bench_general_experts.py "../$n" "../weight-run/$n-old"
    python3 -m research.bench_joint "../$n" "../weight-run/$n-final"
done
python3 -m research.check_weights .. ../weight-run ../weight-run
```

The [receipts](../evidence/general-weights.json) reuse #50's measured
nonregional control packets and CPU. This run re-encodes both complete
regional packets and uses the public CLI to restore them. The selection
replay uses the actual regional and OCX1 bytes and the lengths of the
discarded Joint 2 and OCM1 alternatives. It checks byte equality with
the winning framed file, the source digest, an external comparison of all
restored bytes, every group minimum and the prior ordinary stream length.

Staged encode CPU adds the earlier nonregional CLI cost, fresh regional
search and a second framing pass. It charges losing trials. Selector
replay, external comparison, one-time builds and proof checking are
separate. Wall seconds reflect concurrent jobs under variable host load.
Peak memory is the largest individual process RSS in KiB. Installation
sizes exclude the Python interpreter, OS, shared libraries, file system
allocation and optional tools.

## Arithmetic results

Each cell is a complete terminated stream in bytes. For each recipe pair
the slow version appears first. All runs include the full ordinary group.

| Modes | Description | Calgary slow / fast | Canterbury slow / fast |
|---|---|---:|---:|
| 0 | Original OCX1 | 561,259 | 309,532 |
| 5, 6 | Online | 561,181 / 560,924 | 309,625 / 309,318 |
| 7, 8 | Procedural | 560,919 / **560,730** | 309,457 / **309,155** |
| 9, 10 | Rank two | 561,240 / 561,131 | 309,652 / 309,400 |
| 11, 12 | Recursive | 561,109 / 560,984 | 309,617 / 309,339 |
| 13, 14 | Hypernetwork | 561,207 / 561,150 | 309,638 / 309,405 |

The winning configuration on both is mode 8, using seed 7919 and error
divisor 4096. Seed and speed vary together for the two procedural modes.
This comparison cannot isolate their individual contributions.

| Stored bytes | Calgary | Canterbury |
|---|---:|---:|
| Input | 3,141,622 | 2,810,784 |
| Ordinary stream | 560,730 | 309,155 |
| Numeric | 42,086 | 0 |
| Image | 20,009 | 20,213 |
| MNA1 header and frame | 88 | 88 |
| JX01 header including CRC | 13 | 13 |
| Span records | 40 | 24 |
| Group descriptors including mode | 30 | 20 |
| Additional serialized parameters | 0 | 0 |
| Complete archive | 622,996 | 329,513 |
| #50 archive | 623,525 | 329,890 |
| Reduction | 529 | 377 |

| Installed bytes | #50 | New | Change |
|---|---:|---:|---:|
| Regional encoder | 166,544 | 199,312 | +32,768 |
| Native shared reader | 51,832 | 55,928 | +4,096 |
| Shared reader plus CLI and import | 85,056 | 89,152 | +4,096 |
| Default reader including Joint 2 | 161,568 | 165,664 | +4,096 |
| Full default installation | 637,055 | 673,919 | +36,864 |
| Both archives with one shared reader and CLI | 1,038,471 | 1,041,661 | +3,190 |
| Both archives with full installation | 1,590,470 | 1,626,428 | +35,958 |

Both archives are smaller, but the two-file reader-inclusive cost rises.
These are package sizes, not self-extracting ELF measurements. The two
benchmark corpora share an image and are insufficient to predict a general
savings rate.

## CPU, memory and verification

| Measurement | Calgary | Canterbury |
|---|---:|---:|
| Previous staged encode CPU s | 760.13 | 678.35 |
| Reused nonregional encode CPU s | 496.78 | 446.34 |
| New regional encoder CPU s | 558.40 | 474.12 |
| Second framing CPU s | 0.118 | 0.126 |
| Staged encode CPU s | 1,055.29 | 920.58 |
| Previous decode CPU s | 220.99 | 147.36 |
| New decode CPU s | 383.15 | 302.67 |
| Regional encode wall s | 1,006.12 | 859.74 |
| Decode wall s | 468.84 | 387.35 |
| Regional encode peak KiB | 188,052 | 181,028 |
| Decode peak KiB | 168,768 | 167,944 |
| External byte comparison CPU s | 0.043 | 0.019 |
| Cached selection replay CPU s | 0.067 | 0.064 |

The complete archives decoded byte for byte and matched the original SHA-256
hashes. Both production selection replays reproduced the winning files.
The final two native builds used 129.91 CPU s, 241.59 wall s and 345,652
KiB peak. The final Lean check including both measured minima used 23.22
CPU s, 34.64 wall s and 476,496 KiB peak. Development iterations and unit
tests are outside those costs. Five tests passed. Host contention differed
between #50 and this run, so single-run timing differences do not isolate
the marginal cost of calibration.

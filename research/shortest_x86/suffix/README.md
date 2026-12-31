# Overlapping suffix prediction for the Calgary main stream

The opt-in `suffix` search keeps the PR 121 seismic schedule, picture
data, break stream, transformed input, arithmetic coder and original
teacher fixed. Only the PPM predictor and how the post-mixer uses it
change. All fitting is on Calgary. No held-out performance is implied.

## What the champion evidence establishes

The [competition history](https://mattmahoney.net/dc/calgary.html)
attributes a targeted PPM addition to Szewczyk's December 19 entry.
It gives no update equations for her later entries. The previous
[Parsons source analysis](../champions/change.py) identifies two different
rates for tracking loss. The regime experiment adapts those rates to
absolute bit error, accelerating the mixer when the short average runs
high. It omits the original byte-log-loss threshold and cooldown.
It added 72 bytes relative to the same discount model without the monitor.

The strongest reproducible evidence came from Epstein's public
[codec.hpp](https://github.com/Eppie/calgary-corpus-challenge/blob/640505db0003a1e0ba8d91b3be26e9c48e63cb91/codec.hpp).
We inspected its PPM node updates, sibling ordering, discount and
fallback equations, and the separate mixer features for low and high
orders. These observations led to the following differential test.

* [compare.py](compare.py) checks the reviewed source digest after
  newline normalization and compiles just its PPM structure locally.
  It feeds previously recovered bytes from MinArc's teacher stream into
  both implementations. No foreign code is checked into this experiment.
* We compare the conditional probability of the next bit at each active
  prefix after flooring both scores onto MinArc's common 12-bit grid.
  The original fixed table had room for 16626856 decisions before the
  conservative stop. There were [zero differences](reference.json).
  Increasing only that table's capacity in the reference allowed all
  18022496 decisions and 8699636 nodes. Again we observed
  [zero differences](expanded.json). The reference normally operates
  on its own transformed input, so this limit is specific to the test.
* The comparison covers one PPM component on this trace. It does not
  establish equality of internal floating point values or reproduce
  Epstein's transform, arithmetic coder, retrieval or neural networks.
  The selected MinArc model deliberately changes the PPM parameters.

## Why this helped

PR 121 assigns a known byte's mass to its longest matching context.
The new predictor adds scores for that byte along the matching suffix
chain. Each suffix receives the preceding escape mass. Its conditional
scores contribute to the two children of each bit prefix. Only after
prediction does the learner append the bit. Completed bytes add missing
trie edges and increment the first existing match. Thus even a long
context with very few observations can defer to repeated evidence in
shorter contexts.

The selected model uses depth 12, count discount 13/16, and escape
weight 3/4 times the sum of distinct and singleton counts. A singleton
therefore contributes twice the escape weight of a repeated symbol.
The model keeps 16-bit saturating counts. The mixer doubles the PPM
residual after constructing the derived confidence input. The unmodified
teacher and the post-mixer see the same past bits at replay time.

| Experiment | Main | Packed | Best ELF |
|---|---:|---:|---:|
| PR 121 control | 496323 | 13307 | 570999 |
| Add overlapping context scores | 496063 | 13234 | 570666 |
| Overlap with count aging | 496063 | 13249 | 570681 |
| Reference-like PPM | 495807 | 13285 | 570461 |
| Reference-like PPM with order split | 495927 | 13297 | 570593 |
| Simplified 3/4 discount, escape 2 | 495811 | 13233 | 570413 |
| Same, with two-timescale update | 495836 | 13280 | 570485 |
| Same discount, double residual | 495670 | 13238 | 570277 |
| Singleton weighting, 13/16 discount, double residual | 495559 | 13270 | 570198 |
| Same with 2.25 multiplier | 495585 | 13264 | 570218 |
| Same with 2.5 multiplier | 495623 | 13260 | 570252 |

Compared to PR 121 the selected model saves 764 main bytes and 37 packed
bytes. Before arithmetic rounding, the first ten teacher lanes saved
741.88086 estimated bytes and the last two saved 21.93802. Signal lane
numbers belong to the transformed stream. These are not original-file
compressed lengths. The ELF includes 37467 seismic sample bytes, 4573
break bytes, 18249 stored picture bytes and 1080 loader/mask bytes.
The packed region contains the 4800 seismic header bytes as well as
code and model constants. Four implicit picture zeros are excluded.

## Search and checks

Each screen reports mixed loss in bits, standalone PPM loss in bits,
and allocated nodes after 524288 predictions. [First](first.json)
tests twelve controls and mechanism changes. All twelve were linked.
[Second](second.json) explores sixteen simplifications and interactions.
We retained the three lowest losses and the regime experiment.
[Third](third.json) tests sixteen combinations, keeping the three best.
[Fourth](fourth.json) varies only residual scale, keeping the two best.
The prefix preferred 2.5, but the full stream preferred 2.0.
Every trial starts from an empty model.

The [six batch ledgers](audit.py) give the full prices, hashes and
arithmetic pass summaries. The teacher cache supplies causal context
signals and outcomes, never cached PPM forecasts. The experiments
recompute those forecasts online. Each price includes the complete ELF,
an arithmetic round trip with 8064 implied bits and an inner ELF handoff
check. [Suffix.lean](Suffix.lean) proves arithmetic facts about positive
aging, count and escape weights, first-hit updates, accumulation and index
bounds. [Prices.lean](Prices.lean) certifies the minimum across the 42
measured prices supplied to Lean. These proofs do not establish floating
point equivalence, formal verification of the executable or optimality
over untested settings.

## Reproduce

Use Linux x86-64, GCC 14.2, Python 3.12 and Lean 4.19. Run from the
repository root. SEED is the PR 99 image whose digest is listed in
[tempering](../tempering/README.md). CALGARY contains the 14 original
files. SIGNALS is the single pinned 576719872-byte teacher trace, checked
by [screen.py](screen.py). EPSTEIN is the pinned external header above.
Use fresh private directories for all experiments.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" suffix audit
python3 "$cli" suffix build BUILD_DIR SEED CALGARY SIGNALS
python3 "$cli" suffix native NATIVE_DIR SEED CALGARY SIGNALS
python3 "$cli" suffix bench SEARCH_DIR SEED CALGARY SIGNALS
python3 -m research.shortest_x86.suffix.compare TEST_DIR EPSTEIN SIGNALS
python3 -m research.shortest_x86.suffix.compare FULL_DIR EPSTEIN SIGNALS expand
python3 -m unittest research.shortest_x86.suffix.test_suffix
```

Build regenerates the winner's predictions and both layouts. Native
also runs the hash-checked ELF in an empty directory with no environment
or input, then compares stdout to the concatenated originals. Bench
recreates the four screens and six batches and checks their digests.
Only the ELF itself is needed for standalone extraction.

## Native receipts and research cost

The [570413-byte candidate](discount-native.json) and the
[570198-byte minimum](native.json) both returned status zero, empty
stderr and all 3141622 bytes in manifest order. The selected executable
has SHA-256 `038d1a108946fe6ed9404bb79bf9789b2aad0a8deac9b56decdfd564a27b6f1b`.
A [fresh build](rebuild.json) compared byte for byte equal. Both runs
produced output SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Other candidates underwent component checks only.

The winner ran in 1296.779 wall seconds, with 1151.315 CPU seconds
including its harness and a 757656 KiB child peak RSS. The audit sums
6807.597 measured CPU seconds for the two differential tests, four
screens, six complete build batches, fresh rebuild and both native
replays. Parent CPU and waited child user/system times are included.
Batch costs already contain initialization and pair subtotals. Wall
times overlap. This research total excludes the preexisting seed and
cache, source inspection, ordinary regression tests, proofs and CI.

# Three tier forecasts in the arithmetic stream

The manual `tier-direct` frontier runs the PR 201 recall model and two
final probability corrections over full Calgary. It retains the existing
byte model, transforms, object inference, line breaks, GEO and PIC readers.
The resulting executable carries **no rank packet, word list, correction
trace or pretrained weights**. The two modes learn from reconstructed text.

## Forecast and update order

After a word ends, walk each tier's binary neural rank model along its
more probable branch, keeping the product of branch probabilities in Q24.
The greedy path is a proposal, with no guarantee of a globally most
probable leaf. Missing ranks abstain. A proposal votes only while its
spelling matches all observed letters and the known bits of the next byte.
The signed magnitude is the path probability relative to uniform, in Q8
capped at 1024. This tests one proposal per tier, not marginalization over
every dictionary entry.

Twelve signed coefficients are indexed by tier and observed prefix length
(0, 1, 2, or at least 3). The integer correction to the original probability
p is the sum of weighted votes times p(32767-p), divided by 2^40 toward
zero. Clamp to [0,32767]. After observing the bit, update the coefficients
using the corrected error. After observing the delimiter, train the actual
rank path **before** moving the word to the front. Tiers retain separate
weights. The warm/cold variant aliases only the latter two recall banks.
Object lanes bypass correction. The original learner always updates with
its original internal probability.

The encoder replays a SHA-256 pinned, 18,022,496-event teacher trace
instead of re-training unchanged upstream state for each policy. The
decoder computes both stages online. All 8,064 inferred events still
participate in state updates. The arithmetic verifier encodes and reads
back the 18,014,432 coded events. The rank model has 22,264 word types
and 211,127 hot, 96,030 warm and 49,784 cold training events.

## Costs

| Model | Main | Best packed | Fixed | ELF bytes | Change |
|---|---:|---:|---:|---:|---:|
| Incumbent | 493023 | 14781 | 61369 | 569173 | 0 |
| Independent | 493036 | 15663 | 61369 | 570068 | +895 |
| Warm/cold recall | 493037 | 15673 | 61369 | 570079 | +906 |

Packing covers reader code, parameters and the first 4,800 GEO bytes.
The remaining 37,467 GEO bytes, 4,573 line-break bytes, 18,249 PIC bytes
and 1,080 loader and mask bytes complete each ELF. Both orientations and
keys 0 and 87 are priced. The frozen winners use columns and keys 0, 87
and 87 respectively. The 25-policy rank-only result does not predict the
ordering of these complete programs. Even a free extra reader would leave
both modified arithmetic streams larger than the control.

[Measurements](direct.json) include elapsed and CPU seconds, child peak
RSS in KiB, ideal lengths, packed charges and hashes. Model state includes
2,580,480 bytes of weights and retrieval for independent banks or 1,728,512
for shared banks, plus the common 22,264-entry word pool, pointers and
calibration state. These runtime arrays are zero-initialized. The shared
probe is charged once. Build figures include the separate packing searches.
The published measurement uses parallel workers. The CLI runs serially.
The historical seed and upstream signal capture, tool installation and
exploratory work are outside this benchmark.

[Direct.lean](Direct.lean) proves bounds on signed products, the midpoint
grid, neutrality of zero evidence, causality and cache equivalence assuming
identical deterministic updates and the same lane schedule.
[DirectPrices.lean](DirectPrices.lean) checks the minimum among all twelve
measured charges. Native replay checks the cheapest layout of each model,
not every layout. Lean does not verify the C++ implementation or establish
a global compression optimum.

## Reproduction

Use the same private seed, corpus and signals as [tier-sharing](README.md).
No incumbent file is required. The control is rebuilt and hash checked.
Use a new executable work directory on Linux x86-64 with GCC 14.2, GNU
binutils, Python 3.11+ and Lean 4.19.

    cli=research/shortest_x86/frontier_cli.py
    python3 "$cli" tier-direct audit
    python3 -m unittest research.shortest_x86.tier_sharing.test_direct
    lean -DwarningAsError=true research/shortest_x86/tier_sharing/Direct.lean
    lean -DwarningAsError=true research/shortest_x86/tier_sharing/DirectPrices.lean
    python3 "$cli" tier-direct bench NEW_DIRECTORY SEED CALGARY SIGNALS

The full run is manual and writes report.json and best.run in the private
work directory. Only aggregate evidence and code belong in the repository.

The shared setup receipt separates a replay of signal verification and
probe compilation from the timed teacher execution. The rebuilt probe
matched the timed binary byte for byte. Probe RSS was not sampled. The
build peak is the child high-water mark, and native peak RSS is per
process. The first concurrent attempt to rerun the control exited
unsuccessfully without a recorded status. The reported control time is
for the separate retry. Failed attempts are excluded from timings.

# Choosing vocabulary capacity and what a slot means

`vocabulary` extends the [PR 135 word predictor](../followers/README.md).
For the exact-size objective we minimize actual main bytes plus packed
bytes, then add 61,369 fixed bytes. The best tested setting learned a
separate bias for each **pair of word age and use count buckets** at 4,096
slots. It cut 70 main bytes and added 17 packed bytes, saving 53 overall.
With 8,192 slots the same change saved 163 bytes relative to ordinary FIFO
at that size. All data are in-sample full Calgary measurements.

## Two different capacity questions

1. **How much repetition fits?** The [profile](profile.json) counts
   379,205 eligible, delimiter-terminated transformed words, 22,264
   distinct, 9,350 seen once. It uses the decoder's text lanes, ASCII
   letters and high bytes, 24-byte spelling limit and separator rules.
   These are not original English word counts. At 32,768 slots all types
   fit. Beyond 22,264 slots FIFO insertion indices on this stream stay
   identical, although the compiled decoder price can still change.
2. **Which model saves the most bytes?** The optimal tested capacity
   depends on the scoring rule and the compiled layout. A bigger
   vocabulary retains alternatives which also compete for probability.
   The learned weights, normalization and later updates change together.
   Even the smallest arithmetic stream can lose after decoder costs.
   We measured each full candidate or reused an equivalent trace as
   detailed below. There is no claim of an optimum over all capacities.

[distance.py](distance.py) computes an exact LRU reuse curve in one pass
with a Fenwick tree. A repeated word needs one plus the number of distinct
words since its previous occurrence. The histogram is indexed by that
required capacity. First occurrences are compulsory misses. This
counterfactual uses least-recently-used eviction. The neural candidates
use the replacement policies below.

| Share of the 356,941 possible repeated occurrences | First LRU capacity | Hits one slot earlier | Hits there |
|---:|---:|---:|---:|
| 90% | 1802 | 321234 | 321252 |
| 95% | 3643 | 339092 | 339101 |
| 99% | 8720 | 353371 | 353372 |
| 100% | 22145 | 356940 | 356941 |

For a specified slot price p and miss price q, `optimal` scans the entire
histogram to minimize p times capacity plus q times avoidable misses.
For example, charging four miss equivalents per slot gives 4,674 slots
on this trace. This is an illustrative price, not a byte forecast.
[distance.json](distance.json) records five examples. Tests compare the
curve against explicit LRU caches at all sizes on every six-symbol word
sequence over a three-item alphabet.

## Why rearrange slots?

No vocabulary IDs are transmitted. A word's probability contributes to
the leaf for its next byte, with end and unknown mass handled separately.
Reordering complete scored rows preserves each exact sum. Floating point
addition can depend on iteration order. With unequal transmitted index
lengths a swap argument would instead favor frequent items in cheap
positions. Both statements are formalized in [Vocabulary.lean](Vocabulary.lean).

* **FIFO** replaces the oldest inserted row. The 5,120-slot wrap and
  reset versions replace remainder with a conditional before or after
  increment. The two links reuse the FIFO stream under the proven cursor
  identities. The full bench command recomputes both traces independently.
* **Hot** gives a hit one credit. A replacement cursor halves positive
  credit and skips that slot. Each skip consumes at least one credit.
  At 4,096 slots this increased matches from 333,720 to 343,488 but
  added 360 ELF bytes. Hit count alone selected the wrong alternative.
* **Promote** moves the complete trained row up one level of a binary
  tree when its count exceeds its parent's. Replacements rotate through
  the lower half after filling. **Rank** adds a learned adjustment by
  depth, including a separate unknown entry. It saved 400 main bytes
  compared with promotion alone, 363 after packing. Both lost to FIFO.
* **Count** adds a learned log-count bias to the existing log-age bias.
  **Cross** replaces those separate adjustments with one table of 1,024
  floats in zero-initialized memory. Index zero represents an unknown
  word. Otherwise the index is 32 times bit length of age plus bit
  length of uses since insertion. Scoring and learning use the same
  pre-update index. An observed word is counted only after learning,
  and eviction clears the count. This lets the model distinguish e.g.
  a recently seen singleton from a recently seen frequent word.

## Full Calgary

Every model forecasts 18,022,496 decisions. The 8,064 inferred bits
train the predictor without spending arithmetic bits. The fixed cost
includes 37,467 seismic samples, 4,573 breaks, 18,249 stored picture and
1,080 loader/mask bytes. Packed includes the 4,800 seismic header bytes,
all code and model constants. No vocabulary, learned weights, ID stream
or external tables are needed at extraction time. Cross adds 3,968 bytes
of static bias storage and four bytes per vocabulary row including slot
zero, totaling 20,356 extra table bytes at 4,096 slots before alignment.

The first five pairs are matched controls inherited from PR 135. The
other 16 pairs are new. CPU seconds in the table are pair subtotals,
excluding shared setup. For the two equivalent cursors they cover only
relinking and checking. The packed column uses the better layout.

| Plan | Main | Packed | Columns ELF | Other ELF | Pair CPU s |
|---|---:|---:|---:|---:|---:|
| two-strong | 495559 | 13270 | 570198 | 570208 | 79.83 |
| state | 495399 | 13628 | 570396 | 570412 | 132.23 |
| words | 494089 | 14430 | 569888 | 569905 | 254.58 |
| medium | 494010 | 14446 | 569825 | 569826 | 278.92 |
| large | 493831 | 14432 | 569632 | 569647 | 380.95 |
| fifo8192 | 493958 | 14456 | 569795 | 569783 | 809.13 |
| fifo16384 | 494002 | 14406 | 569777 | 569784 | 1195.88 |
| fifo32768 | 494029 | 14404 | 569802 | 569809 | 1328.85 |
| hot4096 | 494138 | 14485 | 569996 | 569992 | 532.27 |
| hot8192 | 494053 | 14476 | 569898 | 569908 | 798.38 |
| rank4096 | 493801 | 14526 | 569699 | 569696 | 571.64 |
| promote4096 | 494201 | 14489 | 570059 | 570062 | 551.66 |
| fifo3072 | 493898 | 14457 | 569727 | 569724 | 501.59 |
| fifo5120 | 493827 | 14450 | 569646 | 569649 | 587.58 |
| fifo6144 | 493843 | 14452 | 569665 | 569664 | 745.9 |
| count4096 | 493838 | 14482 | 569689 | 569694 | 570.3 |
| count8192 | 493823 | 14485 | 569677 | 569681 | 817.13 |
| cross4096 | 493761 | 14449 | 569579 | 569592 | 551.77 |
| cross8192 | 493795 | 14456 | 569620 | 569632 | 803.28 |
| wrap5120 | 493827 | 14446 | 569642 | 569644 | 14.83 |
| reset5120 | 493827 | 14446 | 569642 | 569645 | 13.46 |

The inherited words, medium and large models have 512, 2,048 and 4,096
slots. The other two inherited controls have no word head. Lean proves
attainment and the lower bound over the [42 ledger entries](Prices.lean).
Python checks grouping, source hashes, byte prices, the correspondence of
the Lean list to receipts, and the winner's standalone receipt. These
checks do not prove compiled code or floating point correctness.

## Reproduction

Use the PR 99 seed, manifest-checked Calgary and pinned signals described
in [the suffix experiment](../suffix/README.md). Supply private paths
and a fresh, nonexistent output directory for each command. Exact ELF
hashes depend on the compiler and linker. We used Debian GCC 14.2.0 on
x86-64 with the inherited -O3 probe and -Oz freestanding link.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" vocabulary audit
python3 "$cli" vocabulary bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" vocabulary build BUILD SEED CALGARY SIGNALS
python3 "$cli" vocabulary native NATIVE SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.vocabulary.test_vocabulary
```

Bench reproduces the two diagnostics and all measured model/layout pairs.
Build recreates the winner. Native also verifies the hash-pinned ELF in
an empty directory, with no environment or input, comparing its entire
output against the originals. To reproduce a fast relink after the full
search use e.g. the following command.

```sh
python3 -m research.shortest_x86.vocabulary.relink WRAP SEARCH/fifo5120 wrap5120
```

## Native receipt and costs

The [569,579-byte winner](native.json) ran in an empty temporary directory
with empty environment and stdin from /dev/null. It returned status zero,
no stderr, and all 3,141,622 bytes in manifest order. Only this new
candidate was run standalone. Other new images received link and inner
handoff checks. The winner's SHA-256 was
`890a64362b1ccd19ab3d6341a4e75b4f43386a9ee9835e7627648bc82bfba1bb`.
The exact output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

Native replay took 1,440.218 CPU seconds and 1,534.465 wall seconds
including the harness. Child peak RSS was 777,884 KiB. Timings across
different runs on the shared host do not establish a speedup.
The two trace diagnostics including pilot runs, fourteen full builds
including shared setup per candidate, and two relinks used 10,618.681
CPU seconds. With native replay the metered total was **12,058.899 CPU
seconds**. Each receipt sums parent CPU and child user and system time.
Concurrent jobs have overlapping wall times. Excluded are inherited PR
135 costs, producing the seed and signals, exploratory prefix checks,
two relink setup errors before compilation, development, tests, Lean
and CI. The search is opt-in and ranks by complete executable bytes.

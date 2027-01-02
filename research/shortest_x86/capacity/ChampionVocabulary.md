# Replenishing phrases in the four-rate Calgary reader

This experiment starts from the 569,117-byte reader used by the Fisher
experiment. The original word vocabulary, retrieval and 256 recurrent
lanes remain active. A direct-mapped table of 131,072 entries adds a
continuation prediction after an 8- or 16-byte rolling hash. The hash
uses base 257 modulo 2^32, with zero padding at startup. Both kinds of
collision (table index or full hash) are possible. There is no external
dictionary. The table uses 786,432 bytes of zero-initialized memory plus
the small ring, counters and working state.

At the first bit of each byte, look up the tag and prediction. While
the sentinel prefix matches the predicted byte, add or subtract one
quarter of the confidence level to the final correction logit before
clipping. The neural correction learns from the resulting probability.
Only a completed byte changes the table. Hits promote up to 7. Misses
subtract one, replacing exhausted residents at level 1. Adaptive modes
use a penalty of three if the updated miss accumulator exceeds 3072.
The accumulator loses its top bits (integer division by 64) each byte
and gains 64 on misses. Phrase history follows the reader's coding order.

## Full Calgary

The cheapest layout for each model is shown in bytes. Each total includes
61,369 fixed bytes (37,467 remaining geo, 4,573 side, 18,249 raster and
1,080 framing). The packed reader includes the first 4,800 geo bytes.
Constants and policy selection compile into that reader.

| Policy | Main stream | Packed reader | Complete ELF | Delta |
|---|---:|---:|---:|---:|
| identity | 492931 | 14817 | 569117 | 0 |
| steady8 | 494299 | 14995 | 570663 | +1546 |
| adaptive8 | 494067 | 15026 | 570462 | +1345 |
| adaptive16 | 493101 | 15033 | 569503 | +386 |

For adaptive16 the main stream alone exceeds the control by 170 bytes.
Removing only the extra reader overhead would still leave a loss.
This result concerns the tested four-rate context model and the full
14-file corpus. The separate eight-expert tests use a different reader
and different file boundaries.

## Reproduction

Use Linux x86-64, GCC 14.2, Python 3.12, NumPy and Lean 4.19.0.
Supply the 571,239-byte seed pinned by champions/bank.py, the originals
listed in research/calgary.sha256, and the expanded causal signal file
pinned by suffix/screen.py. Use a fresh absolute output path. Run modes
sequentially to limit memory pressure. Only execute locally built images.

```sh
mod=research.shortest_x86.capacity.champion_vocab
for mode in identity steady8 adaptive8 adaptive16; do
  python3 -m "$mod" "$OUT" "$SEED" "$CAL" "$SIGNALS" "$mode" || exit 1
done
python3 -m "$mod" finish "$OUT"
lean -DwarningAsError=true "$OUT/ChampionVocabPrices.lean"
```

The benchmark compares the cheapest executable per policy with the
manifest concatenation using an empty working directory, no environment
variables and null stdin. The seed and trace are encoder inputs only.
The JSON records component times, image digests and replay receipts.
No executable belongs in the repository.

```sh
python3 -m research.shortest_x86.capacity.champion_vocab audit
python3 -m unittest research.shortest_x86.capacity.test_champion_vocab
for f in Replenish ChampionVocabulary ChampionVocabPrices; do
  lean -DwarningAsError=true "research/shortest_x86/capacity/$f.lean"
done
```

The model lemmas cover the byte prefix, signed adjustment bound and
rolling hash recurrence alongside the earlier confidence and decay
results. Lean checks all four policies, both orientations and keys 0
and 87, and proves attainment and minimality over those 16 recorded
charges. The receipts and C++ conformance tests are empirical. No
compiler equivalence or global optimality claim is made.

The four successful measurements and repacks took 2,195.17 CPU seconds,
and successful replays took 5,754.17 CPU seconds. Two additional replays
ended with signal 9, consuming 2,352.51 CPU seconds before successful
retries of identical images. The failed attempts are retained separately
in the committed JSON. Peak standalone RSS reported was 888,896 KiB.
These totals exclude preparation of shared inputs, development, tests
and CI. Parallel wall times overlap.

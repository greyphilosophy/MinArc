# Single-bank long20 and wide residual heads

[Full Calgary Spark benchmark](WIDE_SPARK.md)

The standalone long20 filter drops the twelve-forecast spread flag.
Hash the last 20 event bits with the high three bits of the single-bank
probability index. The existing predictor already advances its 32-bit
history on every outcome, including implied object bits. The filter reads
that register before learning and updates the correction table only on
coded bits. The million signed table cells start at zero and take 4 MiB
of decoder memory. No table or selector is transmitted.

The optimized index replaces twice the 32-bit multiplier with its low
20 bits. The finite build search also compares update order and integer
expression spelling. The code generator targets Linux x86-64 with GCC
14.2. The [Lean model](Compact.lean) covers the key identity, history
reuse, integer state and correction bounds, shared slot pairing, the
specialist and residual structure, grid coverage and the finite price
minimum. Native compiler behavior, trace provenance, measured sizes and
execution are external checks.

| Reader | Main | Packed | Fixed | Total |
|---|---:|---:|---:|---:|
| Single-bank baseline | 493,002 | 14,768 | 61,369 | 569,139 |
| Earlier separate-history long20 | 492,914 | 14,884 | 61,369 | 569,167 |
| Compact long20 | 492,914 | 14,832 | 61,369 | 569,115 |

The packed section includes the first 4,800 GEO bytes. Fixed charges are
37,467 remaining GEO, 4,573 side, 18,249 raster and 1,080 framing bytes.
Mask 1, columns, key 87 attains the minimum across eight source forms,
two orientations and two keys. Mask 5 ties it. See [the receipts](compact.json).
These are fixed-build prices. The architecture search makes no universal
optimality claim.

The mask 1 executable exited successfully with empty stderr and recovered
all 3,141,622 bytes exactly in an otherwise empty directory with an empty
environment and closed input. Recovery took 1,270.44 seconds wall time and
peaked at 802,588 KiB RSS. The receipt records both SHA-256 digests.

## Reproduction

Use fresh paths and the original PR 99 seed, Calgary directory and private
single_keep.forecast from the twelve-model cache. From the repository root:

    python3 research/shortest_x86/frontier_cli.py head-search compact WORK SEED CALGARY SINGLE_KEEP_FORECAST

This checks the pinned forecast and stream digest, builds 32 layouts, selects
the smallest and runs it in isolation. The full run is manual. For a wide
candidate, use its **raw** forecast, adding --long20 for the filtered variant:

    python3 research/shortest_x86/frontier_cli.py head-search wide-native WORK SEED CALGARY RAW_FORECAST v22000_h18 --long20

The wide search holds four 512-unit heads, one shared 80-dimensional word
projection and retrieval depth 32 fixed. Its 2 × 2 × 2 design separates
vocabulary size, residual readouts and specialization. Crossing each with
the standalone long20 correction gives sixteen tests. No change to the
general compressor or GPU dependency is required.

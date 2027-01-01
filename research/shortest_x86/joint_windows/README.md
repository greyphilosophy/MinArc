# Joint search over five causal windows

Run from the repository root with Lean 4.19 on PATH.

```sh
python3 -m optimization.x86 proof-search joint-windows audit
python3 -m optimization.x86 proof-search joint-windows bench OUT SEED UPPER ROUTED CALGARY
```

Use a new private OUT directory. SEED is the 569,283-byte width-96 ELF
from PR 188. UPPER and ROUTED are its capacity experiment's two raw
forecast files (upper/forecast and routed/forecast), checked by SHA-256.
CALGARY contains the 14 manifest originals. The audit uses only aggregate
receipts and Lean. Keep raw forecasts, corpora and linked programs private.

## Search space

The signal at time t uses only outcomes before t. For each span, select
one if the 64-dimensional retrieval model has strictly lower summed Q24
charge than the 96-dimensional predictor over that many previous decisions.
A tie selects zero. Implied decisions advance time with zero charge. Both
models always learn the same bit. The common PPM state advances once after
both updates. This independence permits exact regrouping by vote pattern.

| Bit | Allowed decision counts | Selected |
|---|---|---:|
| 0 | 8, 16, 32, 64 | 8 |
| 1 | 128, 256, 512, 1024 | 256 |
| 2 | 1536, 2048, 4096, 8192 | 2048 |
| 3 | 12288, 16384, 32768, 65536 | 65536 |
| 4 | 131072, 196608, 233472, 327680 | 233472 |

Scan all 18,022,496 decisions once, accumulating the two charges by
20-bit signature. Recursively project each group of four bits to a selected
bit. At each of the 1,024 leaves, the independent minimum in each of the
32 resulting cells supplies both a lower charge and a candidate table.
This covers 2^42 combinations, with no monotonicity constraint on the table.
The winner is rechecked using only five running sums, then arithmetic
encoded and independently read back. The scanner compares all 32,768
integer charge entries against the freestanding computation. If the lower
bound and replay disagree, the benchmark stops without certifying a minimum.

## Measured prices

The previous lengths (index 598) have a 493,282-byte floor. Index 724,
mask 0xfeaee080, attains 493,277 bytes. The last 22 bits of the first
header word carry the arithmetic length. The upper ten bits carry five
two-bit span indices. The second word carries the complete routing table.
All lengths and masks use the same packed reader, columns layout, prefix
key 0 and a one-MiB mapped packet. Only the written part costs file bytes.
The compact comparison rewrite is inapplicable across a 64 KiB boundary.
The measured prefix retains the full loader comparisons and mask string.

| Bytes | Incumbent | Joint |
|---|---:|---:|
| Main payload | 493491 | 493277 |
| Packed reader and shared data | 14423 | 16259 |
| Configuration | 0 | 8 |
| Other fixed bytes | 61369 | 61369 |
| Complete ELF | 569283 | 570913 |

Fixed bytes are 37,467 seismic, 4,573 breaks, 18,249 stored raster and
1,080 loader. Four terminal zeros are supplied by mapping. The packed
region includes 4,800 bytes of shared seismic data before packing, decoder
code, initialization, constants and layout overhead. No external neural
weights are required. With the eight-byte header, a strict win requires a
packed reader of at most 14,628 bytes, a further reduction of 1,631 bytes.
The winning file remains the existing control.

## Proof boundary

Lean checks the mixed-radix indexing and header, rolling sum identity,
integer ranges, regrouping for equal decisions, and the lower bound over
arbitrary Boolean tables. It checks 1,024 aggregate floors and the winning
32 pairs, then applies the QuantEnvelope transcript bound. The feasible
minimum theorem permits tables that exceed packet capacity to be omitted.
The minimum includes the control as a separate comparison. Other readers,
trained models, length grids, and routing mechanisms remain open.

Forecast generation, histogram projection, ELF pricing, and actual execution
are empirical. The arithmetic theorem assumes the aggregate charges match
the projected cells and the coder satisfies the normalized transcript and
termination hypotheses. This is a bounded certificate, not a proof of C++
or x86 execution. The CPU ledger covers a reproducible run using pinned
forecasts, including compilation, linking, arithmetic replay and both
standalone runs. Upstream forecasts, development passes and CI are separate.

Both standalone files reproduced 3,141,622 bytes in manifest order in
empty working directories, with empty environment and stdin, zero exit
status and empty stderr. The control used 1,698.513 CPU seconds and
817,692 KiB peak RSS. The joint reader used 1,992.929 CPU seconds and
857,888 KiB peak RSS. From the cached forecasts the reader build cost
4.638 CPU seconds, search including scanner compilation cost 4.030,
and arithmetic replay plus linking and handoff verification cost 14.657.
Two independent builds produced the same joint SHA-256.

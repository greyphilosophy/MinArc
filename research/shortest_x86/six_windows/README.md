# Six causal windows on full Calgary

Run from the repository root with Lean 4.19 on PATH.

```sh
python3 -m optimization.x86 proof-search six-windows audit
python3 -m optimization.x86 proof-search six-windows bench OUT SEED UPPER ROUTED CALGARY
```

Use a fresh private OUT directory, the PR 188 width-96 ELF (569,283
bytes), its upper/forecast and routed/forecast files, and the 14 manifest
originals. The benchmark checks the seed and forecast digests. Only aggregate
charges and execution receipts are needed for the audit.

## Which windows pay?

The two adaptive neural experts (widths 96 and 64) both learn the actual
bit. Shared PPM state advances once per bit. Before coding, vote one if
the second expert has strictly smaller accumulated integer Q24 loss on
the previous w decisions. Implied decisions advance time at zero loss.
All 18,022,496 decisions are included. These are history votes on fixed
forecasts, not additional neural input layers.

The first five ranges match PR 199. I added two short horizons and two
longer ones to test immediate corrections, the gap between the two longest
ranges and memory beyond the old maximum. Group order determines table
bit order. Each row's last column refits the other five lengths and all
table bits. It reports a payload lower bound in bytes.

| Bit | Candidate decision counts | Selected | Omit this vote |
|---|---|---:|---:|
| 0 | 8, 16, 32, 64 | 32 | 493,278 |
| 1 | 128, 256, 512, 1024 | 1024 | 493,278 |
| 2 | 1536, 2048, 4096, 8192 | 1536 | 493,282 |
| 3 | 12288, 16384, 32768, 65536 | 65536 | 493,275 |
| 4 | 131072, 196608, 233472, 327680 | 233472 | 493,283 |
| 5 | 1, 4, 98304, 458752 | 4 | 493,277 |

One pass groups the charges by the full 24-bit signature. Recursively
project four candidate signs to one in each group. At each of 4096 leaves
take the cheaper forecast independently in each of 64 cells. This bounds
all 2^76 length and table settings. Recompute each omission by tying pairs
of cells that differ only in that bit. Dropping bit 5 reproduces every
five-window floor from PR 199 for all four extensions.

Index 1742 uses mask 0xff8ff080f6468c00. Holding the other lengths
fixed, the four-decision vote reverses the cheaper choice for 12 of
32 histories. Tying that vote raises the payload floor from 493,264 to
493,293. This measures conditional usefulness for these experts and this
input. It does not establish statistical independence. The best omission
drops bit 3 at index 1550 and retains the four-decision vote. Both
493,264 and 493,275 were attained by arithmetic encoding and readback.
The omission experiment measures payload only.

## Complete x86-64 prices

| File bytes | Control | PR 199 | Six |
|---|---:|---:|---:|
| Main payload | 493,491 | 493,277 | 493,264 |
| Packed reader and shared data | 14,423 | 16,259 | 16,299 |
| Configuration and table | 0 | 8 | 12 |
| Other fixed bytes | 61,369 | 61,369 | 61,369 |
| Complete ELF | 569,283 | 570,913 | 570,944 |

The six-window layout uses a 12-bit index and 20-bit payload length in
one word, followed by the 64-bit policy. The fixed charge covers 37,467
seismic bytes, 4,573 breaks, 18,249 raster bytes and the 1,080-byte loader.
The packed region includes code, initialization, constants and 4,800
shared seismic bytes before packing. Four final zeros come from mapping.
Online updates need no separate weight file. The one-MiB packet limit
applies to mapped data. The same packed prefix is used throughout the
grid. A strict control win requires a packed reader of at most 14,637
bytes with this payload and header.

## Limits on further windows

The per-event cheaper charge gives a 479,182-byte floor for any choice
between these same two probabilities. It allows knowledge of the outcome.
Grouping by all 24 signs gives a stronger 490,199-byte floor for every
deterministic function of those signs, including every subset. Thus at
most 3,065 additional payload bytes are available from this bank. With
the same fixed costs, packed reader and four-byte configuration, 14 or
more raw table inputs cost at least 2,048 table bytes and cannot beat
the control. At 15 inputs the table alone costs 4,096 bytes and rules
out even a gain over six. Smaller readers, compressed policies, new
signals, probability mixing and changes to the experts remain open.

## Certificate boundary

Lean checks index coverage, header packing, integer ranges, rolling
updates, cell splitting, the two grids of 4096 aggregate lower bounds,
the selected cell charges and the transcript implication for arbitrary
tables. The minimum assumes correct empirical projections, the normalized
QuantEnvelope transcript with termination, and an attaining replay.
In particular, the omission bound assumes each supplied minimum bounds
all six tied projections for that index. Forecast generation, histogram
construction, machine execution and linked prices are empirical. Failure
to attain the rounded lower bound stops certification. The comparison
includes the fixed control and previous standalone five-window result.

## Standalone verification and compute

Two builds produced the same six-window SHA-256. In separate fresh
directories with empty environment and stdin, the control and that
six-window ELF exited zero with empty stderr. Both reproduced all
3,141,622 bytes in manifest order, checked byte for byte and by SHA-256.

| Stage | CPU seconds | Wall seconds | Peak RSS (KiB) |
|---|---:|---:|---:|
| Reader build and input checks | 6.693 | 16.576 | |
| Scanner build and joint search | 5.669 | 10.463 | |
| Both arithmetic replays and linking | 31.188 | 46.603 | |
| Standalone control | 1,758.817 | 1,791.831 | 817,692 |
| Standalone six | 2,048.711 | 2,081.700 | 858,048 |

The ledger uses one full search including omission replay and one
standalone run per executable. Runs overlapped. CPU includes parent
and child user and system time. Costs start from pinned forecasts.
Upstream forecast generation, development reruns and CI are separate.
The audit reports its own time. No corpus, executable or raw forecasts
are included in the repository.

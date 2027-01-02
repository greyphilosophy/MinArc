# Four recurrent heads with one word predictor

Each of four 512-unit MinArc heads has its own initialization and byte readout.
The byte forecast averages their logits. A single 80 × 2,048 projection reads
all four blocks at word start. The word model combines this with fixed taps
and three context embeddings, then predicts over either 4,096 or 22,000 slots.
Updates at the delimiter use the frozen snapshot. Both variants use 32 retrieval
neighbors. The decoder learns online and feeds the existing arithmetic mixer.
No weights, vocabulary or rank stream travel separately. This tests a MinArc
design, without assuming that it reproduces a champion's internal network.

## Full Calgary results

All counts are bytes for the cheapest of four layouts per row. The packed
reader includes the first 4,800 GEO bytes. Fixed costs include remaining GEO
(37,467), side stream (4,573), raster (18,249) and framing (1,080).

| Model | Arithmetic | Packed reader | Fixed | Linux x86-64 ELF | Change |
|---|---:|---:|---:|---:|---:|
| Incumbent | 493,023 | 14,781 | 61,369 | 569,173 | 0 |
| Four heads, 4,096 slots | 493,532 | 14,986 | 61,369 | 569,887 | +714 |
| Four heads, 22,000 slots | 493,560 | 14,951 | 61,369 | 569,880 | +707 |

Moving from 4,096 to 22,000 slots cost 28 stream bytes and saved 35 packed
bytes. The seven-byte net gain came from packaging. Relative to the incumbent,
the larger model lost about 525 ideal bytes in the first coding group and
13 in the second. Even eliminating its 170-byte reader premium would leave a
537-byte deficit. With that reader unchanged it needs to reach 492,852 stream
bytes to win outright.

| Model | Forecast incl. setup (s) | Packaging (s) | Standalone (s) | Reader peak KiB |
|---|---:|---:|---:|---:|
| Incumbent | 377.770 | 42.513 | 1,405.088 | 798,876 |
| 4,096 | 878.504 | 24.824 | 3,070.893 | 1,506,716 |
| 22,000 | 1,936.228 | 21.566 | 5,028.911 | 1,512,832 |

These are successful wall times with overlapping jobs, using g++ 14.2 and
a precomputed private signal file. They exclude signal generation and retries.
The first 22,000-slot replay failed without a recorded status. A second
received signal 9 after about 312 seconds during memory pressure. The same
binary succeeded after memory became available. Run the readers serially.

The cheapest ELF per model ran in a fresh directory with empty environment
and closed input. Each exited successfully and reproduced all 3,141,622 bytes
of the 14 files in corpus order, verified byte for byte. See [prices.json](prices.json)
for hashes, group losses, resource measurements and all layout prices.

## Scope and reproduction

[FourHeads.lean](FourHeads.lean) checks block indexing, shared projection
access, frozen updates, paired slot bounds and deterministic replay in the
abstract model. [Prices.lean](Prices.lean) certifies the minimum over the
12 measured pairs (three models, two orientations, two keys) and the strict
break-even threshold. It assumes the measurements. It does not verify C++
floating-point semantics or establish a global architecture optimum.

From the repository root, use the private inputs for the
[direct arithmetic experiment](../tier_sharing/README.md) and a new work path.

    python3 research/shortest_x86/frontier_cli.py four-heads audit
    python3 research/shortest_x86/frontier_cli.py four-heads bench NEW_DIRECTORY SEED CALGARY SIGNALS

The audit checks the saved receipt and generated certificate without the
private files. The bench rebuilds and tests the executables. Keep all bench
outputs private. See [Spark instructions](SPARK.md) for distributed CPU
forecasting followed by native packaging and verification.

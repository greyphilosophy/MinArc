# Sparse expert activation

Use Linux x86-64, GCC 14.2 and Lean 4.19. From the repository root run

```sh
python -m research.shortest_x86.capacity.sparse /tmp/cal/book1 --jobs 5 --output /tmp/book.run > /tmp/report.json
python -m unittest research.shortest_x86.capacity.test_sparse
```

The serial standalone.py entry accepts --sparse INPUT OUTPUT. Keep the ELF
local. Lower the job count to reduce simultaneous memory usage.

## Capacity and state

A plan is [available, active K, banks B, width]. The first K−8 slots
are shared. The remaining eight active slots come from one of B persistent
banks. Thus available = K + 8(B−1). K ranges over 16,32,48,64 and B over
1,2,4,8. Each K includes a dense control. Hold width at 30, rates at 64/64
then 1/64, steering at 15/16 and the phase budget at 32768 misses.

Route once per byte from the low byte of the completed history register
(initially zero). For these powers of two the multiplicative hash modulo B
reduces to the low bits of that byte. The private bank keeps its recurrent
state, context rows and output weights between visits. Physical slot IDs
seed the hidden perturbation. Logical indices retain the differentiation
schedule. Prediction, averaging, temporary gradients and parameter updates
use K lanes. The count prior and global phase clock are shared. No route
bits or external parameters are supplied to the reader.

Sparse.lean proves in-range injective activation, active count, dense
identity, shared and disjoint slots, causality, retention under masked
updates, bank reachability for this grid and incremental tensor cost.
Every extra bank reserves 8 × 33025 × 30 × 4 = 31704000 bytes. This
is model storage, independent of ELF file length. The generated Lean
certificate checks plan order, distinctness and the minimum of all
48 measured prices. It does not establish equivalence of the C++ code
to the equations or optimality beyond this finite policy family.

## book1 measurements

Each row gives the cheapest static ELF across -Oz, then -Oz with
-fno-tree-ter or -fno-inline individually. The stream includes termination.
Other bytes cover headers, padding, constants, initialization, routing,
prediction, switching, decoding and output. RAM is the writable segment
including the output buffer, excluding stack. Encode and replay seconds
are offline benchmark observations under concurrent load. Compilation,
search and Lean checking are outside the ELF. Timings are unsuitable for
isolating routing overhead. Every row's cheapest image ran from an empty
directory with empty environment and null stdin. stdout matched all 768771
input bytes. The other two compiler variants per row were priced only.

| Available | Active | Stream | Other | ELF | RAM | Encode s | Replay s |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 16 | 238577 | 1944 | 240521 | 68371075 | 44.25 | 53.42 |
| 24 | 16 | 238700 | 2152 | 240852 | 100075075 | 57.631 | 94.381 |
| 40 | 16 | 239710 | 2152 | 241862 | 163483075 | 60.588 | 101.155 |
| 72 | 16 | 240837 | 2152 | 242989 | 290299075 | 45.101 | 93.269 |
| 32 | 32 | 238243 | 1944 | 240187 | 131779075 | 77.764 | 130.058 |
| 40 | 32 | 237638 | 2168 | 239806 | 163483075 | 81.231 | 223.694 |
| 56 | 32 | 237990 | 2168 | 240158 | 226891075 | 91.085 | 258.23 |
| 88 | 32 | 238613 | 2168 | 240781 | 353707075 | 123.385 | 291.064 |
| 48 | 48 | 238139 | 1960 | 240099 | 195187075 | 179.261 | 275.831 |
| 56 | 48 | 237594 | 2168 | 239762 | 226891075 | 164.7 | 360.099 |
| 72 | 48 | 237749 | 2168 | 239917 | 290299075 | 204.789 | 198.355 |
| 104 | 48 | 238172 | 2168 | 240340 | 417115075 | 173.397 | 292.363 |
| 64 | 64 | 238086 | 1960 | 240046 | 258595075 | 156.896 | 204.205 |
| 72 | 64 | 237589 | 2152 | 239741 | 290299075 | 149.398 | 281.425 |
| 88 | 64 | 237716 | 2152 | 239868 | 353707075 | 122.655 | 280.066 |
| 120 | 64 | 237953 | 2152 | 240105 | 480523075 | 91.104 | 238.777 |

The 72/64 minimum switches after 33190 bytes. Compared with 32/32 the
stream saves 654 bytes and the decoder costs 208 more, saving 446 overall.
Against dense 64/64 the net saving is 305 bytes. The 40/32 alternative
keeps the active count unchanged from the old winner and costs only
65 bytes above the grid minimum. The entire batch took 19m11s wall time
with five workers. The upper active boundary won, so the experiment
does not resolve whether more active experts would help.

See [the Spark runbook](SPARK512.md) for the separate 512×512 experiment.

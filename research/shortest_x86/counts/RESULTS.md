# Calgary moving-count results

The smallest executable in the measured menu is **571,662 bytes**. It
uses the low bit and bit 15 of the preceding history word (mask 0x8001
in slot zero). These are the boundary bits for the change in a 15-bit
sliding count. The decoder keeps their joint value, including which of
00 and 11 gave zero change. This is a context for a learned predictor.
There is no transmitted moving-average series.

| Component in bytes | Control | Winner |
|---|---:|---:|
| ELF, loader, constants | 998 | 998 |
| Encoded masks | 104 | 106 |
| Arithmetic packet including termination | 13,127 | 13,117 |
| Unmodified tail | 557,441 | 557,441 |
| Total | 571,670 | 571,662 |

The main, object and side coding algorithms of the heavyweight model did
not change. The eight-byte gain comes entirely from the outer packet
and mask. The 334 entries comprise 189 first-pass builds including
the control, 17 refinement builds, 116 spacing builds and 12 direct
models. Some descriptions have equal length. In the first pass, explicit
8-bit, 16-bit and difference counts cost at least 571,684, 571,687 and
571,697 bytes respectively. Endpoint features require no new instructions.

## Direct Calgary alternatives

Each row is a complete x86-64 executable. Reader includes ELF headers,
constants, instructions and any padding. Packet includes all count, rank,
mode and correction bits plus arithmetic termination. All rows decoded
exactly. CPU columns exclude compile/link, included in phase totals below.

| Model | Packet | Reader | Total | Encode CPU s | Decode CPU s |
|---|---:|---:|---:|---:|---:|
| Prior byte | 1,428,746 | 762 | 1,429,508 | 1.149 | 2.047 |
| Density change | 1,316,557 | 849 | 1,317,406 | 1.840 | 3.058 |
| Nested counts | 1,320,165 | 848 | 1,321,013 | 0.807 | 2.696 |
| Forced bits | 1,590,975 | 877 | 1,591,852 | 2.391 | 0.767 |
| Uniform rank splits | 2,451,651 | 929 | 2,452,580 | 35.329 | 8.834 |
| Learned rank splits | 1,325,925 | 988 | 1,326,913 | 11.980 | 8.943 |
| Rank + RS | 1,364,978 | 1,219 | 1,366,197 | 7.950 | 8.800 |
| Rank + index | 1,355,223 | 1,096 | 1,356,319 | 9.811 | 8.630 |
| Change + adaptive RS | 1,319,275 | 1,171 | 1,320,446 | 2.576 | 0.701 |
| Change + adaptive index | 1,317,999 | 1,116 | 1,319,115 | 0.628 | 0.698 |
| Rank + adaptive RS | 1,328,527 | 1,361 | 1,329,888 | 29.018 | 29.223 |
| Rank + adaptive index | 1,327,251 | 1,257 | 1,328,508 | 21.821 | 8.047 |

For the 19,510 eligible blocks, 16,959 were perfect copies and 2,551
had one incorrect symbol. Positional correction needs only four bits
to identify a symbol in a 16-symbol block. A second GF(256) syndrome
uses eight. Adaptive RS still added 3,040 bytes to the density-change
model, compared with 1,709 for the adaptive index. These are local
tradeoffs under this block rule, with the fallback and changed model
updates charged. Other prediction sources could behave differently.

## Resource measurements

Linux x86-64, Intel Xeon Platinum 8573C, GCC 14.2.0, Lean 4.19.0.
Single-threaded jobs shared the machine. CPU is user plus system with
children. Wall intervals overlap. RSS is the maximum process high-water
mark in each job, including compilers, not a simultaneous sum.

| Phase | CPU s | Wall s | Peak KiB |
|---|---:|---:|---:|
| direct | 121.015 | 177.122 | 28,132 |
| adaptive | 97.420 | 170.527 | 26,056 |
| prefix | 435.379 | 669.520 | 34,048 |
| refine | 42.639 | 43.352 | 34,048 |
| spacing | 260.722 | 265.359 | 34,048 |
| handoff | 0.754 | 0.748 | 34,048 |
| Shared native replay through control | 1,218.485 | 1,402.435 | 757,696 |

**2,176.414 CPU seconds** cover the six search and verification phases
and one complete control execution. This includes both compilers for
direct alternatives, every losing proposal and all diagnostic prefix
reconstructions. The input to the specialist is a saved checkpoint.
Building that original checkpoint from raw files is outside this run.
No cold encode time is claimed.

The winner and the control produced byte-identical 587,465-byte inner
ELFs after actual exec. Their SHA-256 is recorded in handoff.json. We
ran the control all the way through that shared image once, checked the
exit code, compared all 3,141,622 bytes and checked all 14 component
hashes. The winner was stopped at handoff. The control time is a shared
replay measurement, not an independent timing of the winner. The output
SHA-256 is 3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124.

Additional measured work separate from the above benchmark includes
226.042 CPU seconds to repeat the eight original direct builds (same
eight hashes), 14.066 for a final rebuild and certificate audit, 11.696
for Counts.lean and 3.940 for the final Minimum.lean, and 14.220 for the
final ten tests. Prior diagnostic builds, failed development attempts,
earlier test runs, editing, evidence formatting, transfer and process
startup outside timers are excluded. No total for the entire development
session is inferred. Per-row timing and hashes are in evidence.

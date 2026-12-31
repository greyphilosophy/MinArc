# Calgary results for the seven OCM1 builds

The smallest replayed image was **OCM1 at 656,629 bytes**.
The comparison covers one solid stream of 3,141,622 bytes in the
[14-file manifest](../calgary.sha256) order, SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`. This is a development corpus.
All seven full stdout comparisons passed. A separate run of the winner
from / with an empty environment matched every original file at its
known offset, including all 14 manifest hashes and EOF.

| Route | Payload B | Other B | ELF B | Δ B vs OCM1 | Transform s | Encode s | Link/build s | Decode s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OCM1 | 654,257 | 2,372 | 656,629 | +0 | 0.472 | 20.715 | 0.288 | 27.940 |
| nibble | 691,967 | 2,394 | 694,361 | +37,732 | 0.516 | 21.289 | 0.345 | 27.763 |
| delta | 809,696 | 2,402 | 812,098 | +155,469 | 0.243 | 26.958 | 0.218 | 25.499 |
| transport | 804,972 | 2,414 | 807,386 | +150,757 | 0.255 | 20.207 | 0.301 | 26.183 |
| d2 | 746,461 | 2,720 | 749,181 | +92,552 | 0.432 | 19.775 | 0.349 | 28.753 |
| E4 | 747,654 | 2,720 | 750,374 | +93,745 | 0.290 | 20.926 | 0.354 | 23.471 |
| Frob3 | 689,192 | 2,406 | 691,598 | +34,969 | 0.506 | 19.243 | 0.248 | 27.121 |

The transport saves 4,712 bytes against plain delta.
Every switched representation changes the byte stream observed by OCM1,
including its word, case and character-class contexts. This experiment
does not isolate how much each individual context contributes.

## Timing and memory

Linux x86-64, Intel Xeon Platinum 8573C, GCC/G++ 14.2.0, Lean 4.19.0.
Single-threaded codecs, sequential search on a shared host, one pass.
Timings are user plus system seconds for the driver and its children,
including pipe transfers. No idle-time correction or speedup inference.

| Stage | CPU seconds |
|---|---:|
| Input, Lean checking and table generation | 7.891 |
| Shared encoder compilation | 3.090 |
| All transforms and input staging | 2.713 |
| All OCM1 encodes and payload staging | 149.113 |
| All ELF builds and reads | 2.102 |
| All extraction runs | 186.730 |
| Comparisons, hashing, selection and output remainder | 0.080 |
| Total search and verification | 351.719 |

Wall time 352.019 s. Largest individual child RSS
460,280 KiB. Measurements end before JSON formatting,
temporary directory cleanup and the following separate checks.
The extra exhaustive pair tests and Lean cost replay took 13.597
CPU seconds including regeneration. The independent winning ELF replay
took 35.336 CPU seconds, 35.398 wall seconds and
142,720 KiB peak RSS. These check costs are separate from extraction
and from the original seven trials.

The measured generator preceded two additional proof blocks on Dirichlet
powers and transport. Regenerating with those proofs produced byte-identical
460,130-byte output (SHA-256
`77985f05e30d4ef5c17833c1a3167ac3c418993d9889b14c954d16201fb85327`).
The expanded generator took 9.479 CPU seconds in that replay. Existing-output
guards and CLI wiring were added after the timed run.

See [raw results](calgary.json) and [instructions](README.md).
The prior [compact switching reader](../../proofs/COMPACT_SWITCH.md)
has a recorded 632,336-byte result on this stream. It was outside this
OCM1 experiment and was not rebenchmarked.

# Learning from failed predictors in the independent x86-64 optimizer

Run from the repository root on Linux x86-64 with NumPy, Python 3.12,
GCC 14.2, GNU binutils 2.44 and Lean 4.19. Use new output directories.
Only execute images you built and trust locally.

```sh
python3 -m optimization.x86 output-residual /path/to/calgary run1
python3 -m optimization.x86 output-residual /path/to/calgary run2 --memory run1/residual.json
python3 -m unittest optimization.test_rediscover
lean -DwarningAsError=true proofs/Rediscover.lean
cd research/shortest_x86/output_search
python3 test_residual.py
lean -DwarningAsError=true Residual.lean
python3 residual_check.py
python3 residual_check.py --ledger ../../../run1/residual.json --replay /path/to/calgary ../../../run1/winner.run
```

## Search

The input is the checked 14-member Calgary manifest. Member boundaries
are available to the encoder. The native reader receives all selected
ranges and widths as compiled constants. It writes the concatenation in
manifest order. The external split into named files is outside this
benchmark. Neither the corpus nor native images belong in the repository.

[The residual screen](../../REDISCOVER.md) offers column layouts from
single-term delays even when subtracting a delayed multiple increases
the packet length. The cheapest measured single-term parent at a winning
width is classed as failed if it ties or loses to the raw/zlib control.
Failed here refers to the screen. Its packet cost never enters native
selection. The optional memory reads those widths from a previous ledger
and retests a single-lag difference and a layout on each member. Identical
programs are priced once. The measured run is cold. No previous ledger
is required by the executable.

Starting from the independent [sequence reader](SEQUENCE.md), compile
four complete programs in this order. On ties retain the earlier image.

1. Keep the unmodified sequence control, boundary 1 and features 3.
2. For failed parents only, replace six existing predictor inputs with
   delayed neighbors, column position and a modular gradient.
3. Use these contexts at all winning layout widths.
4. Regroup the original bytes by column at those widths. After native
   decoding, scatter each column back, including incomplete final rows.

Screened composite transforms can supply widths, but the fourth program
always regroups original bytes. Every proposal is compiled from scratch
and checked against the complete original. These commands leave ordinary
archives and the specialist executable unchanged. The menu excludes
unscreened widths, other context definitions and per-region combinations.

## Evidence and limits

The JSON includes all fully priced screen packets, offsets, failed parent
evidence, native image hashes, bytes, user/system/wall seconds and peak
RSS. Overall timing includes manifest validation, screening, specialization,
compilation, linking, encoding, native verification and checkpointing up to
the final timing sample. Encoder totals include compilation. Native timing
includes process launch and output capture. Costs outside those two timers
include decoder compilation and linking. Maximum RSS is reported separately
for the driver and largest child, not a simultaneous high-water mark.
Python startup, development, local testing, the preliminary incomplete
screen before fixing empty-program handling and CI are outside this run.

Lean proves the logical column decomposition, causality of delayed taps,
byte residual inversion and retention when rescuing a failed candidate.
The numeric certificate relies on externally measured lengths. Python
audits the ledger. Native execution checks the actual reader, compiler,
scatter loop and arithmetic packet. No proof of compiler correctness,
global optimality, independent invention of the supplied operations or
held-out generalization follows from this experiment.


## Full Calgary measurements

| Plan | Packet | Other ELF bytes | Total | Encode CPU | Reader build and other CPU | Replay CPU | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| control | 695,965 | 2,939 | 698,904 | 47.499 | 0.796 | 69.236 | 211.431 |
| failed | 677,587 | 3,125 | 680,712 | 49.285 | 0.396 | 89.906 | 173.010 |
| joint | 679,004 | 3,268 | 682,272 | 45.839 | 0.545 | 48.108 | 98.034 |
| layout | 682,003 | 3,101 | 685,104 | 36.510 | 0.288 | 61.192 | 98.482 |

All times are seconds. Discovery including input checks took
10.385 CPU, 23.482 wall. The entire measured search
used 454.912 user + 5.111 system = 460.023 CPU,
604.502 wall. Driver and child peaks were 57,212 and
73,600 KiB respectively. Each native reader recovered all
3,141,622 bytes. Relative to the 698,904-byte control,
the measured minimum saves 18,192 bytes.

The geo screen transferred width 4 from a 68,134-byte difference
versus 68,434 baseline. The pic screen transferred width 216 despite
a 59,811-byte difference versus 56,466 baseline. Only the latter
qualified for the failed-only context plan. Those are zlib screen
measurements. The native totals above include all code, layout constants,
ELF headers, arithmetic termination and any file padding.

A second replay of the saved 680,712-byte winner alone in an empty
directory with stdin disconnected and an empty environment also matched.
This cost another 59.257 user and 0.392 system seconds (59.924 wall).
It overlapped the last candidate. See residual.json for both hashes.

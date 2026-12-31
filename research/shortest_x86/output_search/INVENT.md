# Synthesizing byte operations from failed lags

Run from the repository root on Linux x86-64 using GCC 14.2, GNU binutils
2.44, Python 3.12, NumPy 2.3.5 and Lean 4.19.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m optimization.x86 output-invent /path/to/calgary new-output
cd research/shortest_x86/output_search
python3 test_invent.py
lean -DwarningAsError=true Invent.lean
python3 invent_check.py /path/to/calgary
```

The [previous discovery](RESIDUAL.md) supplies the failed lag and region
through its checked ledger. The experiment reuses that evidence and rebuilds
the complete control. No corpus file name or desired expression is supplied
to the synthesizer. For a delay w the leaves are delays 1, 2, w−1, w,
w+1 and 2w. Append one leaf at a time using byte addition, subtraction,
XOR, AND or OR. Retain six candidates per depth up to depth three.
Deduplicate by exact output on the sample only. The screen minimizes
empirical conditional byte entropy times sample size plus two bits per
occupied joint cell on 16,384 evenly spaced positions. This is a heuristic.
It sees target bytes during training and does not estimate held-out gains.

One leader per depth replaces slots 12, 15 and 16, deepest first, after
sufficient local history. The expression tree and slot choices are compiled
into the freestanding reader. Intermediate arithmetic is bounded by four
byte operands. Masking just the final result preserves the low byte for
every operation in the grammar. No screen, NumPy, ledger, compiler or
external model is needed at decode time. All ELF file bytes count.
The reader emits the concatenation in manifest order with no names.

Lean establishes that evaluation depends only on the local past and the
exact finite minimum given measured lengths. The Python audit regenerates
the ranking and headers. Compiler behavior, timings, measured lengths and
native verification are external evidence. Only three linked programs are
priced, with ties retained by the control. The experiment does not certify
other finalists, arbitrary instruction sequences or the specialist reader.

The screen compared 96, 153 and 169 new sample signatures across the
three depths. With u the byte 216 back, v the byte 432 back and a the
previous byte, the leaders were u OR v, 3u modulo 256, and (3u modulo
256) XOR a. These were generated from the input, not written into the
encoder. One synthetic test checks recovery of an XOR recurrence with
sparse disruptions at a different lag.

The first replacement lost 240 bytes. A follow-up pairs each generated
byte with u as its high byte in slots 5 through 7 instead, preserving the
six learned contexts. The ledger includes both stages. The CLI now runs
the three programs together. The external audit regenerates all three
headers and checks their hashes. Runtime includes synthesis, compilation,
linking, encoding and full native replay. The prior screen is reused
(10.385 CPU seconds originally). Its cost is separate. Startup, tests,
CI and time between stages are outside the reported execution times.

| Reader | Packet | Other ELF | Total | Encode CPU | Other build CPU | Replay CPU | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| control | 677587 | 3125 | 680712 | 66.000 | 0.286 | 76.664 | 170.867 |
| invent | 677757 | 3195 | 680952 | 36.272 | 0.214 | 35.867 | 74.183 |
| paired | 676713 | 3199 | 679912 | 28.588 | 0.490 | 53.486 | 83.068 |

All times are seconds. Encode includes encoder compilation. The two stages
together used 298.840 CPU and 330.057 elapsed, including
0.933 CPU for setup and synthesis.
Peak driver and largest child RSS were 41712 and 73344 KiB.
All three reproduced all 3,141,622 bytes. Paired saved 800 bytes net.

# Finite prefix mixtures for compact grammar

Run on Linux x86-64 with GCC 14.2, binutils 2.44 and Lean 4.19.
Use a private destination. The images contain the input. Supply the
augmented compact grammar control trace (little-endian uint16 per bit,
MSB first). Pass - for TRACE to generate aug-shared.trace inside the
private output directory and record capture costs in the report.

```sh
python3 -m optimization.x86 output-levin CALGARY TRACE /tmp/private-prices
cd research/shortest_x86/output_search
python3 levin_check.py /tmp/private-prices/levin.json --private | diff - LevinPrice.lean
lean -DwarningAsError=true Levin.lean
lean -DwarningAsError=true LevinPrice.lean
python3 -m unittest test_levin
```

At each bit, depth three assigns prefix 0 to the base, 10 to a
4-bit probability bin, 110 to an 8-bit bin and 111 to an exact 12-bit
bin. Lower depths stop earlier. Each bin estimates one frequency with
32 base pseudo-observations, halving counts at 2048. The reader sums
routes for the same outcome recursively, rounding each branch half up
and taking the complement for zero. Base feedback is unchanged. No
side table, training set, route id or external model is needed at replay.

The cached pass orders native builds by log loss. It eliminates none.
All forecast hashes must match native encoding. Each ELF runs with
empty environment, null stdin and a fresh directory. The verifier
compares all stdout bytes and requires successful exit and empty stderr.
The output is one manifest-ordered stream. The original filenames and
boundaries are external to this benchmark.

Separately, levin_check groups verified programs by output, counting each
image hash once. A gamma byte count makes arbitrary images prefix-free
for this analysis only. The reported numerator uses denominator 2^scale.
This diagnostic cannot be subtracted from ELF bytes. The native reader
pools bit outcomes and does not enumerate executable files at runtime.

Levin.lean proves finite class bounds, normalization, equivalent-route
pooling, recursive rounding and support, search permutation invariance
and the strict break-even obligation. LevinPrice checks measured sums.
Trace identity, compilation, execution and times are empirical. No
universal coding constant, global minimum or neural-reader result follows.

## Full Calgary, 3,141,622 bytes in sample

| Depth | Packet | ELF overhead | Total | Replay CPU s | Trial CPU s |
|---|---:|---:|---:|---:|---:|
| 0 | 695682 | 2790 | 698472 | 39.15 | 73.31 |
| 1 | 698036 | 2922 | 700958 | 38.42 | 71.21 |
| 2 | 695453 | 3111 | 698564 | 39.40 | 81.54 |
| 3 | 695471 | 3029 | 698500 | 40.35 | 85.50 |

The benchmark consumed 324.04 CPU seconds including 12.17 for screening,
160.78 seconds elapsed. Trial CPU includes replay. Worker memory high
water marks, BSS, termination-inclusive packet sizes and split timings
are in levin.json. Cache creation and post-run audits are separate.
Added BSS is 98,312 bytes. The four distinct descriptions share one
output and yield zero whole bits of pooled gain under gamma framing.
Depth three needs 29 fewer overhead bytes at the same packet to win.

# Causal two-layer mixer discovery

Run from the repository root with the pinned 571239 ELF, signals and levels from the branch search and the 14 Calgary files.

```
front=research/shortest_x86/frontier_cli.py
python3 "$front" derivative-mixer audit
python3 "$front" derivative-mixer bench NEW_DIRECTORY CALGARY CONTROL CACHE
python3 "$front" derivative-mixer cached NEW_DIRECTORY CALGARY
python3 "$front" derivative-mixer native NEW_DIRECTORY CALGARY
```

The first 262144 events supply the screen and conditional gradient sums.
Pair eight recent teacher miss histories by normalized gradient similarity,
encoding the four labels in a 16-bit immediate. Compare recent, grouped,
two-bank and seven-bank routes. The seven keys are global, file, prefix,
history, misses, order and confidence with depth. Each row holds 16 floats.
Seven banks reserve 114688 bytes of zero-initialized correction storage.
Some plans feed the previous signed error or its running mean into the bias.
Others use the final error and the pre-update downstream slope for the first
layer. This local approximation ignores clipping, odds interpolation,
rounding and future online updates. The decoder learns after each outcome.

Both layouts of every plan went through full cached forecasting, arithmetic
round trip and linking. The two batches ran concurrently in separate score
orders. The ledger combines them in global screen order with control first.
Plan 1 with shared projections and transposition won by 9 bytes. Its
496311-byte stream saved 12 and its 13236-byte packed reader cost 3 more.
The remaining 61683 cover loader and mask (1080), seismic samples (37781),
line breaks (4573) and stored picture (18249). The decoder restores four
implicit zeros. No trace or trained model ships with the executable.

Measured search CPU was at least 1385.045 seconds including the probe.
Batch wall times of 1834.81 and 957.39 seconds overlap. The first sums
completed phases and repeated setup after interruption. Lost partial work
and orchestration gaps are unmeasured. Cached verification added 56.633 CPU
seconds and matched all 3141622 bytes. Three failed control runs used
36.530 CPU seconds and a fourth was interrupted without a receipt.
The first winner attempt used 36.649 CPU seconds before signal 9.

Learning.lean covers indexing, local integer algebra, synchronized causal
updates and finite selection. Ledger.lean certifies the minimum over the
36 recorded prices. The Python audit checks source hashes and accounting.
Compilation, measured bytes, floating point and native execution remain
empirical. Calgary supplied both selection and evaluation data.

## Native status

All three direct runs of the unmodified winning ELF ended with SIGKILL
and zero output. No standalone reconstruction claim is made. The table
includes the first attempt above. Peak RSS is in KiB, times in seconds.

| Attempt | User | System | Wall | Peak RSS |
|---|---:|---:|---:|---:|
| 1 | 31.568750 | 5.079847 | 54.537696 | 544152 |
| 2 | 268.700986 | 6.005888 | 276.744767 | 593688 |
| 3 | 89.165655 | 3.800058 | 93.363858 | 562584 |

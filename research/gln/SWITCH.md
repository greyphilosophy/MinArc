# All 32 GLn context subsets in compact OCSW

Mask **19** wins at **632,186 bytes** on the full Calgary stream.
It enables the nibble, transported difference and Frobenius contexts.
It saves 598 payload bytes, adds 448 reader bytes and saves 150 bytes
overall against the freshly built, byte-identical 632,336-byte control.
Four subsets win. All four use the transported difference. The smallest
payload belongs to mask 15, but its extra 576 reader bytes outweigh its
93-byte payload advantage over mask 19.

## Reproduce

Use an x86-64 Linux host, Lean 4.19, Python 3, GNU C++17, GNU ld and zlib
development headers. Follow the [manifest join](README.md) to prepare
`solid`. Choose a fresh executable path and a writable executable temp
directory with space for scratch files.

```sh
python3 minarc.py gln solid restore.run --switch --jobs 4 > prices.json
./restore.run > recovered
cmp solid recovered
python3 research/gln/switch_price.py prices.json
python3 research/gln/test_switch.py
```

By default the builder runs a joint independent-interval replay for all
32 streams, then runs the best, empty and full-mask executables. Add
`--replay-all` to execute every ELF individually. The regular SFX and
OCM1 commands are unchanged. Use trusted inputs. The runner builds and
executes local binaries. It accepts a single 1-byte to 64-MiB stream.
The training trace uses 40 temporary bytes per input byte, and the expanded
trace uses 80. Both coexist briefly. Allow more space for packets, grids,
compiler files and images. The decoder never reads the traces.

## What the search varies

[Nibble, transport, divisor, Eisenstein and Frobenius](MIXER.md)
use the same five rolling keys as OCM1. Bits 0 through 4 enable them in
that order. The compact reader applies each as an adaptive calibration
of the final OCSW prediction. Each key and current bit prefix select one
of 262,144 signed accumulators in a private 1 MiB bank. Each accumulator
starts at zero and learns from the error of its own corrected base score,
regardless of the switch choice. The rounded contribution is bounded by
96 log-odds units in either direction. The sum adjusts the main forecast
and its two temperature variants, leaving the guided forecast unchanged.

This independence lets one training pass serve the whole search. The
compact reader compiles away inactive channels. No learned correction
weights, selector for the mask, or additional fitted parameters travel
outside the measured executable. The divisor and Eisenstein tables are
embedded when used. The prior [OCSW dynamic program](../../proofs/COMPACT_SWITCH.md)
selects among four forecasts at widths 64, 256, 1024, 4096 and 16384.
All 32 masks picked 16384. A width change only changes the one-byte grid
value and stream, so each mask needs one linked image.

## Full Calgary prices

One concatenated 3,141,622-byte development stream in
[manifest order](../calgary.sha256). SHA-256
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
The [machine-readable report](switch-calgary.json) includes all 160
grid prices. N, T, D, E and F are the five mask bits in order. CPU times
per mask are the marginal five-grid arithmetic search and ELF build.
Shared costs and extraction are separate below.

| Mask | Inputs | Payload B | Other B | ELF B | Δ B | Search CPU s | Build CPU s |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | Control | 623,068 | 9,268 | 632,336 | +0 | 8.526 | 0.778 |
| 1 | N | 622,845 | 9,604 | 632,449 | +113 | 7.486 | 0.713 |
| 2 | T | 622,658 | 9,604 | 632,262 | -74 | 7.615 | 0.764 |
| 3 | N + T | 622,514 | 9,796 | 632,310 | -26 | 8.549 | 0.900 |
| 4 | D | 622,831 | 9,876 | 632,707 | +371 | 7.611 | 0.943 |
| 5 | N + D | 622,657 | 10,068 | 632,725 | +389 | 7.247 | 0.656 |
| 6 | T + D | 622,497 | 10,068 | 632,565 | +229 | 6.708 | 0.768 |
| 7 | N + T + D | 622,399 | 10,004 | 632,403 | +67 | 7.440 | 0.828 |
| 8 | E | 622,828 | 9,876 | 632,704 | +368 | 7.087 | 0.634 |
| 9 | N + E | 622,676 | 10,068 | 632,744 | +408 | 7.033 | 0.563 |
| 10 | T + E | 622,496 | 10,100 | 632,596 | +260 | 8.527 | 0.807 |
| 11 | N + T + E | 622,421 | 10,004 | 632,425 | +89 | 6.220 | 0.928 |
| 12 | D + E | 622,670 | 10,324 | 632,994 | +658 | 7.061 | 0.972 |
| 13 | N + D + E | 622,564 | 10,260 | 632,824 | +488 | 7.063 | 0.915 |
| 14 | T + D + E | 622,408 | 10,260 | 632,668 | +332 | 6.459 | 1.083 |
| 15 | N + T + D + E | 622,377 | 10,292 | 632,669 | +333 | 7.391 | 0.897 |
| 16 | F | 622,866 | 9,572 | 632,438 | +102 | 8.276 | 1.043 |
| 17 | N + F | 622,735 | 9,780 | 632,515 | +179 | 7.472 | 1.078 |
| 18 | T + F | 622,523 | 9,796 | 632,319 | -17 | 6.520 | 0.749 |
| 19 | N + T + F | 622,470 | 9,716 | 632,186 | -150 | 7.463 | 0.684 |
| 20 | D + F | 622,681 | 10,068 | 632,749 | +413 | 6.959 | 1.287 |
| 21 | N + D + F | 622,597 | 9,972 | 632,569 | +233 | 7.974 | 0.897 |
| 22 | T + D + F | 622,410 | 10,004 | 632,414 | +78 | 8.804 | 0.674 |
| 23 | N + T + D + F | 622,399 | 10,100 | 632,499 | +163 | 6.460 | 0.928 |
| 24 | E + F | 622,686 | 10,068 | 632,754 | +418 | 8.613 | 1.109 |
| 25 | N + E + F | 622,627 | 10,004 | 632,631 | +295 | 6.357 | 1.041 |
| 26 | T + E + F | 622,420 | 10,004 | 632,424 | +88 | 8.210 | 1.099 |
| 27 | N + T + E + F | 622,433 | 10,100 | 632,533 | +197 | 7.698 | 1.005 |
| 28 | D + E + F | 622,577 | 10,260 | 632,837 | +501 | 6.719 | 0.706 |
| 29 | N + D + E + F | 622,562 | 10,292 | 632,854 | +518 | 6.862 | 0.979 |
| 30 | T + D + E + F | 622,378 | 10,292 | 632,670 | +334 | 7.953 | 0.694 |
| 31 | N + T + D + E + F | 622,432 | 10,324 | 632,756 | +420 | 7.500 | 0.660 |

## Winner accounting

The fitted parameters use 10 bytes, packed guidance 96 bytes and grid
ID one byte. The 192 regions use 4,978,212 renormalization bits, 273
selector bits and 384 closing bits. The 32-bit guard and 3 padding bits
give a 622,363-byte coded stream. With the 107 bytes of side information
the payload is 622,470 bytes. ELF and program headers cost 232 bytes.
All remaining code, constants, alignment and static support cost 9,484
bytes. The three active correction banks add 3 MiB of zero-filled runtime
storage. The executable produces the original concatenation without
filenames, boundaries or CRC. No external model or proof is required.
Winner SHA-256
`3f9ffca17ffa50bea1a8ec08fdd7453a6ce419bd2aee7f7ab72e6ab9cdc3e4f8`.

## Proof and verification boundaries

[Switch.lean](Switch.lean) proves the bijection between five Boolean
choices and masks 0 through 31, the update and score bounds, independence
of each bank, equivalence of packed and masked contributions, and a
one-step agreement condition for replay. The generated Lean certificate
checks the recorded minimum over all 160 prices, charging reader, fitted
fields, guidance, grid byte, arithmetic ending, guard and padding. It
trusts the measured sizes. This is a minimum within the measured search.
The native arithmetic coder, compiler, CPU times and underlying GLn
conjectures are outside the proof.

The batch decoder starts from the fitted metadata, byte count and 32
distinct streams. It has its own interval, selector and cursor for every
mask. It recomputes all contexts from the decoded prefix without the raw
input or training trace. Only after all 32 decisions agree does it advance
the shared state. All 25,132,976 bit positions matched, all 32 end checks
passed and recovered bytes matched every original file and hash. All 32
standalone specializations also ran on a separate 8,320-byte mixed fixture.

## Measured CPU and memory

On full Calgary, masks 0, 19 and 31 also ran as separate freestanding
executables. Each output matched all 14 files byte for byte and by SHA-256.
The other 29 full streams were verified through the batch decoder only.
The first attempt to run the control alongside active encoders was killed
by the host. The successful standalone runs were serialized. This is a
single comparison on a shared Xeon Platinum 8573C host with GCC 14.2,
GNU ld and Lean 4.19.0. Other work overlapped some stages. Avoid inferring
a stable speed ranking from these observations.

| Stage | CPU seconds |
|---|---:|
| Lean table generation | 9.065 |
| Two shared encoder compilations | 16.023 |
| OCSW fitting, control search and base capture | 98.528 |
| Five channel traces | 4.603 |
| 32 × five-grid searches, including control re-encode | 237.865 |
| 32 image builds | 27.783 |
| Lean subset module and price certificate, dependencies cached | 4.451 |
| All streams decoded in lockstep | 127.791 |
| Control ELF | 146.860 |
| Winning ELF | 167.142 |
| All-five ELF | 143.573 |
| **Measured successful stages** | **983.684** |

The first six rows cost 393.867 CPU seconds. The four-worker trace
and grid phase elapsed in 66.808 seconds. Image builds overlapped that
phase. Peak child RSS was 744,044 KiB for batch verification and
705,024 / 707,840 / 709,760 KiB for the three ELF runs in order.
These are individual high-water marks. Timing uses user plus system
CPU, including reads and writes within each timed stage. The total
excludes orchestration outside those timers, the interrupted attempt,
development tests and a separate clean certificate rebuild (20.894 CPU
seconds including dependencies). The CLI also measures end-to-end CPU
and elapsed time on new searches.

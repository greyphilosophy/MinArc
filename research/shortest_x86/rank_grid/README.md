# Probability precision on three independent rank streams

Research only. This measures the repeat-rank substream from the Calgary
three-tier study, outside the production formats. It fixes the prior
winner's split (128 hot, 1024 warm, remaining cold) and neural model
(4-bit clipping, width 512, period 1, 851968 slots, scale 64).
All 356941 repeats are tuning data. First occurrences, spellings, tags for
novel words, separators and other lanes are outside this packet.

| Grid selection | Hot | Warm | Cold | Packet |
|---|---:|---:|---:|---:|
| Legacy 12-bit truncation | 169571 | 115153 | 85608 | 433197 |
| Per-tier grid | 169568 | 115153 | 85607 | 433193 |

Both include termination, 62845 bytes of padded tier tags and a 20-byte
header (little-endian count, split index 4, three model IDs and three
32-bit lengths). Model 82 is unchanged. IDs 193 through 201 in the
experimental reader select grids 1 through 9 for model 82. Grid g uses
12 + g mod 5 bits, truncating the magnitude for g < 5 and rounding to
nearest with half up otherwise. Updates always use the legacy score.
The new reader accepts old packets. The old reader cannot read new IDs.

Winning IDs are 198,82,193. Eight assignments tie, best single shared
grid costs 433195. Independent states make 30 stream measurements
sufficient for 1000 combinations. The conditional bound in Grid.lean
excludes 900 assignments once the minimum is known. This saves no
encoder calls over separate minimization. No Nash solver is needed.
Lean assumes supplied lengths and additive framing. verify.py checks
the table against the proof and exhaustively cross-checks the totals.

The packet saves 4 bytes with an installed reader. Including consistently
formatted Python decoder source costs 436164 bytes before and 436555
after (+391), excluding Python itself. No standalone ELF or full Calgary
improvement is claimed. Keep the old option for single-use distribution.

## Reproduce from this directory

Public checks use Python 3 and Lean 4.19.0.

    python verify.py
    lean -DwarningAsError=true Grid.lean

Private replay needs NumPy, a little-endian host and the trusted signals
file with SHA256 c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b.
Use a scratch copy. Scripts write local packets and chunks.

    python ranks.py /path/to/signals
    g++ -std=c++17 -O3 grid.cpp -o grid
    python meter.py ./grid > actual
    cmp actual sizes
    python meter.py python check.py
    python -I -S old.py legacy.bin recovered
    cmp recovered ranks.bin

GCC 14.2, single thread, one trace. Encoding and C++ decoding all 30 streams
took 2.64 CPU seconds, 2.65 wall seconds, 8064 KiB peak RSS.
The independent Python packet replay (packing plus both decodes) took
58.17 CPU seconds, 57.86 wall seconds, 30016 KiB peak RSS in one run.
These are local replay costs, excluding trace extraction and compilation.
SHA256 of winner.bin is 2c82c085d9fe4efa94d1d876fc53ed8ef446eacae96f34c726b05c1db193ef04.
Only trusted experimental inputs are supported. No corpus data is included.

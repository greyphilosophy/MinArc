# Higher-order predictor discovery in MAB1

The current [recursive search](RECURSIVE_FUNCTIONS.md) extends this two-layer baseline to a configurable 32 layers.

The new search is opt-in. It uses NumPy on the encoder, the existing
OCM1 binary when built, and Lean 4.19.0. Run only on trusted inputs.

```sh
bash core/build.sh
python3 minarc.py abstract input learned.mab --functions
python3 minarc.py decompress learned.mab output
cmp input output
python3 minarc.py compress input combined.min --functions -j 1
```

The first encoder searches a separate MAB1 menu. The last command also
runs the normal General compressor and keeps the smaller file. The
older vocabulary and explicit JSON modes remain available independently.
Discovery accepts nonempty inputs of at most 16 MiB.

## Search and proof boundary

[Functions.lean](Functions.lean) lifts an arbitrary function of reconstructed
history and a cancellable byte operation to an invertible transformation.
The history can be as complicated as the predictor requires, as long as
encoder and decoder use exactly the same prefix. Composition inverts in
reverse order. The synthesis theorem allows the second generator to fit
a fresh function to the first function's residual. It proves exact recovery
and a minimum among the supplied proposals including identity. There is
no claim about functions outside the beam or unexamined schedules.

[The encoder](../optimization/functions.py) uses 16 KiB pages with history
reset and zero padding. It proposes lag one and three lags ranked by byte
agreement from a fixed set of 19. It tries modular affine prediction,
linear extrapolation and Gray coding of a previous byte, with and without a
fitted translation. Slopes include 1, −1 and a nonzero modal estimate from
pairs with invertible differences modulo 256. Each predictor can be passed
to either modular subtraction or XOR. A second layer fits the two best
distinct residuals. Local ranking uses zlib level 1 as a proxy.

The menu includes literal, identity, single-layer, two-layer and conservative
(above 128 local bytes saved) schedules. Each repeated definition is
charged once. Duplicate schedules are skipped. On the actual payloads,
the encoder compares raw, zlib level 9 and OCM1 when available and at least
4,096 bytes. The compiler also replaces two consecutive plain XOR
differences at lag d with one at lag 2d if the result fits the lag bound.
[The pointwise identity](FunctionsTests.lean) uses the same zero boundary
condition. The compact representation reuses the original residual.

Python handles fitting, serialization and entropy decoding. Lean reads
the actual function table, runs the inverse transformations, checks the
winning bytes against the source and compares its price with the supplied
list. The semantic proofs do not certify the Python fitter, the external
codecs or whether the shortlist includes the global optimum.

## Encoding

Whole-main opcode 23 requires the new reader. The 46 fixed bytes comprise
MAB1 magic and output SHA-256 (36), zero ordinary definitions and one-byte
main (4), residual codec (1), original length (4) and program count (1).
Each program has a depth byte followed by one or two five-byte layers.
Each layer has a tag, little-endian 16-bit lag, slope and translation.
Tags 0–5 select an affine, extrapolation or Gray predictor and, by parity,
subtraction or XOR. The slope is ignored outside the affine family.
A nonempty program table adds one byte per page. Slot zero means identity.
The remainder is one residual stream. Any OCM1 header and CRC are charged.

## Full Calgary

All 14 files total 3,141,622 bytes. Every row below includes the same
143-byte MFD1 directory. See [the receipt](../evidence/mab-functions.json)
for every finalist and separate process CPU, wall and peak memory figures.

| OCM1 route | Changed pages | Bytes |
|---|---:|---:|
| General control | 0 | 654,500 |
| MAB1 identity | 0 | 654,458 |
| Single layer | 23 | 660,132 |
| Up to two layers | 25 | 660,060 |
| Same residual after algebraic simplification | 25 | 660,055 |
| Conservative | 3 | 657,257 |

The final search evaluated 23,762 page proposals on 192 pages. It discovered
a repeated lag-216 XOR on three pages. Lag 432 was absent from the initial
lag list. Simplifying its shared definition saved five bytes once. The
two-layer residual saved 83 bytes versus single-layer, offset by 11
extra definition bytes before folding. The winner has **no transform**.
Its OCM1 packet matches General byte for byte. The entire 42-byte saving
is the difference between 88 General framing bytes and 46 MAB1 bytes.

Search took 115.4853 CPU seconds, the incremental fold check 0.0419,
and the mandatory winning replay 30.5265. Total verified encoding cost
was 146.0537 CPU seconds. A separate decode took 31.2431 seconds of CPU.
The 16 additional control and replay checks together used 210.0287 CPU
seconds, including independent reconstruction of raw and zlib streams.
This audit includes that separate decode. Each finalist recovered all
14 files exactly. These are measurements for the MAB1 menu alone.
The optional combined compressor also runs the regular General search.
The General control archive and its 55.2953/19.8343 CPU-second encode
and decode measurements were retained from the previous vocabulary run.
The source packages were built and verified again for this revision.

The first exploration allowed zero slopes and considered 28,264 proposals.
Constant translations and redundant layers consumed beam slots. Restricting
the fitter to nonzero slopes improved the two-layer result from 696,661 to
660,060 bytes before folding. The revised search remains opt-in.

The ZIP comparison stores the MFD1 archive without further compression
and deflates reader source, build script and license. A fresh directory
was used to build and restore each package. Python, unzip, the C++ toolchain
and system libraries are assumed available, as is Lean for MAB1. The
winner costs 680,891 bytes with reader source, compared with 671,166 for
General. Packaging, extraction and clean restoration used respectively
0.0084, 0.0057 and 32.2709 CPU seconds for MAB1, and 0.0084, 0.0037
and 32.8781 for General. The restoration figures include compilation.
No standalone executable or champion record is claimed.

## Reproduction

Use lowercase Calgary files in the originals directory. Stage timings
include child CPU, with some concurrent jobs. Search includes candidate
entropy coding. Verification is a separate encode cost. Additional
independent decodes, auditing and packaging are reported separately.
The recorded fold was added after timing the initial menu, then measured
against the same payloads. A fresh run includes folding directly in search.

```sh
mkdir work
python3 -m research.function_search originals work
python3 -m research.function_replay originals work
python3 -m research.function_controls originals work
python3 minarc.py compress work/input work/general -j 1
python3 -m research.vocabulary_package originals work functions > work/functions-zip.json
python3 -m research.vocabulary_package originals work general > work/general-zip.json
python3 -m research.function_report work > result.json
bash proofs/check-v1.sh
```

# Reversible prefix replacement

## What the Calgary result establishes

Consider one installed reader that can recover either Kamila Szewczyk's
original payload or the modified one. For the measured pair the original
and modified byte strings are distinguishable. The modified stream uses
a one-byte profile tag. Decoder distribution costs are excluded.

| Charged component | Original | Modified |
| --- | ---: | ---: |
| Profile | 0 | 1 |
| Settled arithmetic bytes | 2,955 | 2,947 |
| Join | 0 | 1 |
| Identical suffix | 495,911 | 495,911 |
| Total | 498,866 | 498,860 |

The 75-character alphabet and the 8,192-byte switch point were selected
after looking at the first part of normalized book1. The decoder knows
them through the installed profile. Of 65,440 arithmetic decisions,
12,170 become implicit. The original model's own implicit decisions are
already excluded. Only 7 of the 94 blocks fit this alphabet. No
corpus-wide extrapolation is warranted.

[Splice.lean](Splice.lean) proves several distinct statements.

* `synchronized` proves by induction that skipping determined bits and
  advancing on every bit recovers the original bits, final model state
  and unused tail given a common deterministic step and constraint rule.
  An inconsistent constraint fails at encoding.
* `joinMinimal` checks the measured 32-bit intervals. The suffix starts
  with 0x30c4ec10, outside the new interval. Inserting 0x48 puts
  0x4830c4ec inside it. The original lookahead fits the old interval.
  This certifies the shortest whole-byte join at this fixed cut.
* `calgaryPayload` applies the existing witness theorem. Given successful
  original decoding, exact restoration and the two lengths, no optimum
  of this combined language can cost 498,866 bytes. The true minimum
  could be smaller than 498,860. The target can also be the raw payload
  itself with the identity reader, independently of Calgary extraction.
* `threshold` permits at most five additional whole bytes for a strict
  improvement. Six gives a tie. Packaging the new decoder can change
  the entire ZPAQ price. The result gives no smaller self-contained
  submission and no counterexample within the original decoder alone.

## Reproducing the evidence

Use the [511909 submission](https://mattmahoney.net/dc/calgary-511909.zpaq)
from the [Calgary challenge](https://mattmahoney.net/dc/calgary.html).
Extract the trusted archive separately. The experiment uses a local
copy of its decoder source, pinned by SHA-256, plus the original d and
Calgary BOOK1. The submission, generated translation unit, weights and
corpus are excluded from this repository. Use x86-64 Linux, GCC 14.2,
OpenMP with four threads, Python with NumPy and Lean 4.19.0.

    bash proofs/check-v1.sh
    bash research/replay_splice.sh /path/to/c.C /path/to/d /path/to/BOOK1

The second command is optional and runs two sequential model passes.
The adapter checks normalized text through byte 9,216, including 1,024
bytes after rejoining, compares all seven diagnostic streams, tracked
weights and probability traces, and reconstructs all 498,866 original
payload bytes. [SpliceReplay.lean](SpliceReplay.lean) independently
runs both range encoders from the reference trace, checks the intervals
and compares both complete byte strings including the unchanged suffix.
This executable check trusts the trace as an input. The kernel proofs
do not verify the C++ predictor, Python serialization, hashes or the
full fourteen-file decode. See [recorded results](../evidence/splice-replay.json).

## Transfer to the general compressor

    bash core/build.sh
    python3 minarc.py compress input.bin output.min --splice
    python3 minarc.py decompress output.min recovered.bin
    cmp input.bin recovered.bin
    python3 -m optimization.bench_splice

The opt-in A member learns its alphabet from each input prefix and sends
it explicitly. It requires no third-party model or corpus. MNA8 inherits
MNA7 framing and bank flags. A contains a one-byte tag, four-byte
little-endian prefix length, one alphabet-size byte, sorted distinct
symbols, zero-padded least-significant-bit-first ranks and the raw suffix.
The decoder derives rank width from the alphabet size. A singleton uses
zero bits. Old formats remain readable. Older readers need an update to
read MNA8. A ties keep the incumbent and the existing frontier can still
beat A.

`rightEndpoint` proves that within an unchanged alphabet, extending the
prefix costs at most one byte of ranks per byte removed from the suffix.
Therefore only the last cut for each alphabet needs evaluation.
`rawDominates` rules out eight-bit ranks against the tagged raw fallback.
`safeChoice` proves the abstract strict selector preserves recovery and
cannot increase price. These are local properties of the specified
candidate menu. The general codec uses packed ranks, not the experimental
arithmetic predictor.

[Measurements](../evidence/splice.jsonl) compare the same 8 MiB chunk
setting with and without the flag on one machine, GCC 14.2 and the
default four-thread packer. The development fixture contains 8,192
random binary-alphabet symbols followed by 8,192 random bytes. Its full
archive fell from 9,494 to 9,312 bytes. Text, byte ramp, constant and
noise controls retained their previous sizes. Both paths recovered all
five inputs exactly. These small controls do not estimate general savings.

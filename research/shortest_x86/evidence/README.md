# Evidence-weighted Calgary corrections

This opt-in experiment extends the specialized #243 reader. Leave the default
unchanged. The measured baseline reproduces the #243 executable hash. The
separate #245 single-bank long20 reader (569,084 bytes) is outside this grid.

Each policy shares the neural backbone. For every bit, forecast both heads
before looking at the target. Use the Q16 posterior to mix their Q15 bins.
After observing the bit, multiply the prior weights by the likelihoods of
the observed outcome using bin midpoints. Normalize, round half up and
saturate the rival weight to [1,65535]. The prior starts at 1/2. The
posterior is global across regions. Both trainable heads learn on their
own predictions, with independent banks selected by the last three errors.
The fixed opponent bypasses the correction while the backbone still learns.
The slow and fast opponents have 128 additional float weights each. All
state is reconstructed online. No weights, selector bits or tables are sent
outside the executable.

| Opponent to 1/256 | Ideal coded bytes | Main | Packed reader | Other | ELF | Delta |
|---|---:|---:|---:|---:|---:|---:|
| None (base) | 492930.65674 | 492931 | 14817 | 61369 | 569117 | 0 |
| Bypass (fixed) | 492930.77128 | 492931 | 14921 | 61369 | 569221 | +104 |
| 1/1024 (slow) | 492930.77046 | 492931 | 14974 | 61369 | 569274 | +157 |
| 1/64 (fast) | 492930.72487 | 492931 | 14974 | 61369 | 569274 | +157 |

The coded loss increased by less than 0.12 byte in every case. Different
forecasts led to different arithmetic streams with identical lengths.
A strict win would require 105 or 158 bytes of stream savings at these
reader sizes. Other bytes are 37,467 remaining geo, 4,573 side, 18,249
raster and 1,080 framing. Packed includes the first 4,800 geo bytes and
any uncompacted layout penalty. Total is the measured executable length.

## Reproduction

From the repository root on Linux x86-64 with Python 3.11+, the champion
compiler toolchain and Lean on PATH, run

    python3 -m optimization.x86 evidence-mixer bench PRIVATE_INPUTS NEW_WORK
    python3 -m optimization.x86 evidence-mixer audit
    python3 -m unittest research.shortest_x86.evidence.test_evidence

Bench requires the prepared private checkpoint. See run.py PINS for all
eight exact input hashes. Use the 576,719,872-byte signals cache, prepared
reader, composition.h, fork.h, image.ld, learned.inc, side and the final
558,116 bytes of the unpacked 569,173-byte seed image as packet. Only the
geo and trailer portions of that packet are retained. Work contains private
intermediates and executables. Bench writes regenerated results and Lean
source there. Audit checks the committed receipts without private inputs.

Each forecast covers 18,022,496 outcomes. The arithmetic trace checks both
coding groups by decoding, omitting 8,064 implied bits. Price two matrix
orientations and mask keys 0 and 87, checking the inner handoff every time.
Execute each policy's smallest image alone in a fresh directory with empty
environment and null stdin. Check exit status, stderr, length, combined
SHA-256 and all 14 file hashes. CI checks receipt consistency and compares
576 C++ decisions and updates against Lean. It cannot rerun private inputs.

LearningEvidence.lean bounds the ideal mixture and threshold crossings
under the specified null policy. The ideal one-bit guarantee does not
transfer automatically to rounded state, implied-bit updates or executable
size. Fixed.lean proves integer range, rounding and direction for valid bins
and weights. EvidencePrices.lean proves exact coverage and an attained
minimum over the 16 measured charges. Measurements and native recovery
are empirical inputs. No global optimality or machine-code equivalence
claim is made.

results.json records CPU and elapsed seconds, and peak child RSS in KiB,
per clean build and replay. Builds include forecast compilation, inference,
arithmetic coding and checking, and all four layouts. The shared trace
compiler invocation and preparation of the private checkpoint are excluded.
The first attempt staged side too late for arithmetic replay. After fixing
the order, all clean rebuilds matched the recovered binaries byte for byte.
Runs shared a busy host, so timings are descriptive only.

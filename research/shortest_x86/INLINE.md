# Round 15 · approximate evidence inside the x86-64 exact matcher

The matcher now returns its original length and a signed vote in one
32-bit integer. The existing Ilog call reads the low 16 bits. On a live exact
match, the upper word is zero. Otherwise, a one-bit XOR difference in the
already decoded prefix permits a vote from the current pointer. An optional
fallback saves the successor of the last pointer across a substituted byte
and requires prefix agreement. Both references must precede the cursor.
No pointer table, correction stream or learned parameters are transmitted.

The extra feature enters all 18 adaptive layers before prediction and
training. This costs 16,384 extra float weights (65,536 bytes of zero-filled
RAM), one feature and at most one saved pointer. Each bit adds 18 feature
products and accumulations to prediction and 18 weight updates to training
at the source level. The winning prefix setting disables the saved pointer.
The baseline ELF omits the extra feature entirely.

## Experiment

The teacher and PPM see the original bits and no feedback from the new
channel. The experiment uses the pinned 16-word teacher records and rebuilds
the depth-12 PPM sequence. Both the original mixer and a zero-gain extension
must reproduce the reference main stream. Each nonzero setting starts with
zero weights. For each bit the host checks the prefix, masks the label before
prediction, then updates the mixer and matcher after coding or decoding.
The screen crosses two resume policies, two thresholds and three gains.
It ranks by total log loss on 262,144 bits. Its winner reduces prefix loss
by 1.801 bits, with no change to the prefix stream size. The full comparison
includes the screen prefix. It is an exploratory measurement on Calgary.

The main stream covers 18,022,496 decisions. In both full rows a fresh
process independently range-decodes all decisions, using the same cached
teacher and PPM inputs and retraining from recovered bits. The other fixed
61,760 bytes are geo (37,783), pic (18,275) and side information (5,702).
The packed column includes 4,800 bytes of geo metadata before compression.
The loader includes ELF headers, masks, bootstrap and padding. The optimizer,
trace cache, test harness and proof are offline work.

## Reproduction

From this directory with the same toolchain and dependencies as round 14,
run the following with a fresh output path. The runner requires the pinned
archive, 14-member directory, round-10 input ELF and raw teacher cache.

```sh
python inline_match.py OUT cc.zip cal old signals
python inline_match.py check
python -m unittest test_inline_match
```

The first command writes OUT/round15.json and OUT/winner.run. The other
commands check the committed receipt. Lean checks field separation, route
priority and range, reference bounds and teacher replay under the stated
input hypotheses. The generated proof checks all priced totals and extends
the round-14 finite minimum. Trace authenticity, floating-point execution,
the compiler and native replay remain empirical checks. There is no
lower bound on candidates eliminated by screening or other compressors.

For a fresh standalone replay use `python verify_frontier.py 15 OUT/winner.run cal`.

## Result

| Model | Main | Packed | Loader | Fixed | Total |
|---|---:|---:|---:|---:|---:|
| Exact | 497190 | 12943 | 1222 | 61760 | 573115 |
| One-bit, minimum 6, gain 8 | 497322 | 13038 | 1222 | 61760 | 573342 |

Of 563,025 votes, 292,878 were correct. Full log loss rose by 1,052.279
bits. The extra feature changes the learned weights even where no vote
fires. Selection on this small prefix failed to predict full performance.
Keep the feature disabled. The [receipt](round15.json) records the
12 screening alternatives, control and two complete file prices.

The built winner matches the earlier native replay byte for byte. This
run rechecked the ELF digest, all 14 original members and their offsets
and the 3,141,622-byte aggregate against that receipt. It reused the
native replay and did not run the losing ELF. No native runtime delta
is inferred from the cached runs.

The timed benchmark used 570.122 CPU seconds, including setup 24.433,
PPM and control 365.747, screening 11.434, cached encode/decode
38.020/34.183 and 33.148/36.439, builds 7.301 and 6.267, Lean 13.037
and verification 0.114. The control timings here use the instrumented
zero-gain host. Charging the historical teacher build and capture
(10.287 + 1,721.868) and native winner replay (1,047.570) once gives
3,349.847 CPU seconds. These are benchmark phase costs, excluding
development, unrelated previous searches and regression tests.

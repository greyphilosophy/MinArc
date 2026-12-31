# Joint regional search in General

JX01 competes in the default MNA1 encoder on nonconstant chunks of at
least 32 KiB. The earlier packet wins ties. Use `--no-joint` for the
previous search and rebuild the native programs for JX01 decoding.
The older standalone Calgary ELF and its fixed layout are separate.

## Search space

1. A byte PPM trie walks orders 8 down to 0. Each symbol receives mass
   at its highest supporting order, with leftover mass for unseen symbols.
   The tree resets before an insertion could exceed 2²² nodes. A binary
   prefix sum tree turns the distribution into eight conditional forecasts.
2. A content scan groups ordinary data in source order, even across gaps.
   It tries the original, escaped ASCII capitalization, capitalization with
   CRLF and double-space tokens, and reversal. These are fixed reversible
   tokens, with no external dictionary. At 4 KiB or more the best alternative
   that beats identity on the first 16 KiB by PPM size advances with identity.
3. Each finalist is fully encoded with OCX1, PPM and a hybrid. Five OCX1
   banks learn independently of thirteen residual banks conditioned on
   depth, confidence, disagreement, history, token and adjacent bytes.
   The new banks learn from hybrid error. All three streams include
   arithmetic termination. The shortest wins against literal storage.
4. Blocks of 8 KiB rich in 00/FF bytes vote for a row lag from 8 to 1024
   bytes by sampled XOR population count. Runs of at least 32 KiB also
   compete with a reverse-row 28-feature multiscale raster model.
5. Regions rich in rankable big-endian words use the same prefix screen
   with recursive least squares. Tap counts and decay denominators are
   (8,200), (16,64) and (4,32). Both sides update from original ranks.
   Use the tested IEEE binary64 build with contraction disabled. Cross-platform
   floating point identity is unverified. Every transformed finalist must
   invert exactly before pricing.

Every region starts with fresh prediction state. Ordinary spans form one
shared group. No source names, lengths of corpus files, trained weights,
stored traces or known image widths are supplied. The search is exact over
the priced group combinations for this partition. It can miss a better
partition or discard a representation that would win with a different model.

[Lean](JointGeneral.lean) covers exclusion, probability and mixer bounds,
token inversion, causal row offsets and reversal, adaptive signed residual
reconstruction, the additive minimum and the outer guard. This model assumes
synchronized predictors and correct measured costs. It does not verify C++,
floating point arithmetic, detection accuracy or the range coder.

## Reproduction

Use the raw concatenations and file order from [OCX1](GENERAL_EXPERTS.md).
These are byte streams. Directory metadata is outside the test. Calgary's
pic and Canterbury's ptt5 contain the same 513,216 bytes, so the raster
results share an image. On Linux x86-64 from the project root, run the
following with a fresh output directory for each stage.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/JointGeneral.lean
g++ -std=c++17 -O1 -ffp-contract=off -fopenmp research/test_joint.cpp -lz -o /tmp/test_joint
/tmp/test_joint
python3 -m unittest test_joint_general test_general_experts
for n in Calgary Canterbury; do
    python3 research/bench_general_experts.py "../$n" "../$n-old"
    python3 -m research.bench_joint "../$n" "../$n-new"
    python3 -m research.check_joint "../$n" "../$n-old" "../$n-new"
done
```

The control ran with the previous default at 294c57c, equivalent to today's
`--no-joint`. Staging permitted both searches to run concurrently. The
replay uses both actual competing packets, the measured lengths of the
two discarded control packets and the production selection and framing
code. It requires identical archive bytes. Each wire is separately decoded
by the CLI and checked against the original, including an external byte
comparison. The CLI tests also exercise a fresh end-to-end default search.

## Installation and timing boundaries

| Installed bytes | Previous | New | Change |
|---|---:|---:|---:|
| Online reader plus Python entry point and bank import | 84,032 | 80,920 | −3,112 |
| Above with the Joint 2 reader | 160,544 | 157,432 | −3,112 |
| Default encoder and decoder | 417,711 | 608,311 | +190,600 |

The decoder-only setup uses core/joint_read (47,696), minarc.py (31,287)
and bank_codec.py (1,937). It reads OCM1, OCX1 and JX01 without core/online.
Add core/restore (76,512) for Joint 2. The full setup retains core/online
for encoding and adds core/joint (141,936). The previous online reader
included encoding paths. The saving reflects packaging as well as code.
The counts exclude optional tools, Python itself, system libraries, the OS
and filesystem allocation. Neither archive contains a freestanding reader.

The [receipts](../evidence/joint-general.json) give process CPU in seconds
(user plus system), wall seconds, peak process KiB, all prices and hashes.
The staged estimate adds control CLI encode CPU, native challenger CPU
including detection, rejected screens, losing full encodes and inverse
checks, and a second framing pass. It includes duplicate framing and
excludes the separate cached replay, external comparisons and test harness
setup. Wall times are for concurrent runs under variable load. Do not add
them to estimate single-job latency. RSS is the largest individual process,
not a sum. Final native builds of the two added tools used 55.72 CPU s,
56.04 wall s and 304,092 KiB peak. The Lean check used 16.90 CPU s,
25.52 wall s and 462,320 KiB peak. These one-time costs exclude development
iterations and unchanged dependencies.

## Full-stream prices

| Bytes | Calgary | Canterbury |
|---|---:|---:|
| Input | 3,141,622 | 2,810,784 |
| Previous OCX1 archive | 635,248 | 336,880 |
| Ordinary OCX1 stream | 562,677 | 310,315 |
| Numeric residuals with OCX1 | 42,086 | 0 |
| Raster streams | 19,540 | 19,633 |
| MNA1 header and frame | 88 | 88 |
| JX01 magic, original length, CRC, span count | 13 | 13 |
| Span records at 8 bytes each | 88 | 56 |
| Group records at 10 bytes each | 60 | 40 |
| Complete JX01 archive | 624,552 | 330,145 |
| Saved per archive | 10,696 | 6,735 |
| Old archive with matching reader | 719,280 | 420,912 |
| New archive with matching reader | 705,472 | 411,065 |
| Saved with matching reader | 13,808 | 9,847 |

The span records carry lengths and widths. Each group stores route and
predictor IDs, transformed length and coded length. Stream sizes include
termination. The predictor and representation winners are OCX1 on the
ordinary bytes unchanged, 16-tap residuals with OCX1 on the numeric group,
and raster on all seven image groups. OCX1 with the original numeric words
would cost 44,985 bytes. PPM and the hybrid lost every full group on these
streams. Capitalization improved PPM on both ordinary groups while making
the best overall stream larger. A useful next CPU experiment is to skip
those expensive losing alternatives with a stronger screen.

Both archives together save 17,431 bytes or 20,543 with one matching
reader. Charging a whole new encoder and decoder installation against
these two archives instead increases combined storage by 173,169 bytes.

| CPU seconds | Calgary | Canterbury |
|---|---:|---:|
| Previous full search | 520.72 | 424.44 |
| Additional native search | 915.98 | 790.71 |
| Additional framing | 0.20 | 0.08 |
| Staged full encode estimate | 1,436.90 | 1,215.22 |
| Previous decode | 223.44 | 151.38 |
| New decode | 160.17 | 207.93 |

All four restores matched the source byte for byte and by SHA-256. Both
control wires matched the earlier benchmark. Both selector replays matched
the challenger wires exactly. Decode speed varied in opposite directions
under concurrent load. These single observations do not establish a speedup.

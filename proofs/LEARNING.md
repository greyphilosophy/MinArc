# Learning and alphabet certificates

Run `bash proofs/check-v1.sh` with the pinned Lean toolchain. The studies
used separate experimental codecs. This change adds proofs and saved
descriptor traces only. It introduces no new CLI modes.

## Calgary

[Alphabet](Alphabet.lean) models recursively restricted byte trees.
[Derived](Derived.lean) models child support inferred from observed history.
Hard rules require agreement with the actual path. Soft corrections leave
both outcomes available. The fixed-point bounds cover the denominator,
64-bit products and aging of the two calibration counters.

The two files under [evidence/alphabets](../evidence/alphabets) are the
`benchmark/schedules` exports from MinArc-Recursive-Alphabets.zip and
MinArc-Predictor-Alphabets.zip. Each replay parses and re-emits 192 schedules
covering 3,141,622 bytes, consuming all descriptor bits. CI checks the totals.
The arithmetic decoder supplied the boundaries. These checks do not decode
the original corpus or prove that the inferred bits matched it.

On this study's switching baseline the complete archive went from 623,315
to 623,278 to 623,218 bytes. The last step saved 993 data bits and spent 503
more schedule bits, 8 more tag bits and 2 more padding bits. The optimality
counterexamples require a valid reconstruction in the same language.

## Continuous training

[Training](Training.lean) models MinArc-Normalization.zip,
MinArc-Error-Feedback.zip and MinArc-Natural-Training.zip. Six halvings
suffice for signed 16-bit coefficients at limits of at least 512. At most K
terms bounded by floor(32767/K) have a safe sum. This covers coefficient
sums, without assuming arbitrary products or SIMD operations are safe.
Carrying the complete persistent state preserves a fixed sequence of updates
across frames. Frame-local fitting can still change the sequence.

The feedback test compares accumulated rounded losses with strict 16-bit
or 4-bit thresholds. Its local advantage places no bound on future losses.
On the uninterrupted first 16 MiB of enwik9, the magnitude guard saved
11,904 bytes over the old model. Adding feedback cost 825 bytes.

## Five final fits

[FinalFit](FinalFit.lean) checks neutral Q10 prediction, fixed gain
serialization, bounded updates, gradient direction and the pruning threshold.
Diagonal curvature can be represented by rows with a single active feature.
Joint curvature uses full rows. For either, an exact solution of the normal
equations minimizes the modeled quadratic. The damped, rounded solver need
not satisfy those equations. Even an exact solution optimizes a surrogate.

[FitEvidence](FitEvidence.lean) takes frame measurements from
MinArc-Five-Optimizers.zip (`frames.csv`, `results.csv` and the matched
reader build) on the same prefix. The two frame charges include all maps,
trees, framing, fixed gains and terminated range streams. The file header
costs 48 bytes. The five experimental encoders force the joint packet.

| Policy | Archive bytes | Reader bytes |
| --- | ---: | ---: |
| Matched guard control | 3,598,185 | 100,075 |
| Fixed | 3,597,776 | 104,179 |
| Gradient | 3,597,999 | 104,179 |
| Diagonal Newton | 3,597,746 | 104,179 |
| Joint Newton | 3,597,734 | 104,187 |
| Pruned | 3,605,452 | 104,187 |

The control archive is byte-identical to policy 8. Use its joint-only
reader for comparison, excluding the extra multi-stream validation mode.
Readers include the stripped decoder and wrapper, assuming installed Python
and system libraries. If each independent archive saves exactly 451 bytes,
ten archives offset the extra 4,112 reader bytes when paid once.
This says nothing about future savings on different inputs.

Pruning passed the experimental compute threshold but spent 8,835 extra
range bytes to save 1,117 map bytes. The compute price is a policy choice.
Lean certifies the arithmetic and rankings for the supplied measurements.
Native codec correctness and the measurements themselves remain empirical.

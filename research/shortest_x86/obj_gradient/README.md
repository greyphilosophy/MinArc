# Gradient search on the 569,139-byte Calgary reader

Use `python3 -m optimization.x86 obj-gradient` for the ranked offline report.
Pass `--bench /path/to/single_keep` to rebuild and compare all 63 rows.
Inputs are the private [inheritance](../inheritance/README.md) forecast,
side stream and generated fork.h. Tested with GCC 14.2, Linux x86-64.
No corpus or executable is distributed here.

## Measured effect of changing only obj2

| Context | Whole main stream | Saved | Second-half ideal gain |
|---|---:|---:|---:|
| Unchanged | 493,002 | 0 | 0 |
| Favored bit only | 493,002 | 0 | 0 |
| Favored bit and 16-bit position | 492,969 | 33 | 12.32 |
| Favored bit and previous aligned high byte | 492,975 | 27 | 14.16 |
| All three (opcode_sign) | 492,864 | 138 | 55.84 |
| Combined (joint) | 492,839 | 163 | 62.76 |

The preceding aligned word's high byte is an opcode proxy. There is no
instruction parser. The result suggests a conditional calibration error.
Start with opcode_sign for a reader experiment. It has 8,192 possible
keys and gives up only 25 bytes relative to the ensemble. Its added
packed cost must stay below 138 bytes if all other costs are unchanged.
Neither new reader has been built. No standalone size improvement is claimed.

## Experiment

The common arithmetic prefix includes obj2's mode byte. Then 246,814
bytes supply 1,966,448 coded decisions after skipping 8,064 implied bits.
The original U32 interval is carried through the boundary. For every row
the independent interval reader checks every coded outcome using captured
forecasts, while the fork rules check the implied outcomes. The unmodified
stream matches its original hash. The reconstructed trace bytes match the
manifest. This validates arithmetic replay with external signals, not
standalone reconstruction of a new program.

A context indexes past residuals. Before observing the next bit, form
x = round(-16 S Gcell / (Hcell + 2 S²)), clipped to [-16,16]. The
direct-mapped table resets on tag collision. After use, add p-Sy and
p(S-p) to the cell, where S=65536 and p=2*forecast+1. Forecast and
state updates from the champion are frozen. The postprocessor only
changes the probabilities used by the arithmetic coder.

For the first 983,224 coded decisions accumulate G=sum((p-Sy)x) and
H=sum(p(S-p)x²). Under logit shift kx/256, natural-log loss has quadratic
change proportional to 512 S G k + H k². Choose the nearest integer to
-256 S G/H, or zero for zero curvature, limiting k to [-32,32].
All recorded coordinates satisfy the unrestricted integer minimum test.
The joint feature sums rounded x*k/16 for the first 54 individual directions
with nonzero step and G²>32H, clips to [-16,16], and refits its own step.
Seven later ablations are excluded from the ensemble. Coefficients are
fixed across the second half. Context statistics continue learning causally.
The table reports ideal savings there using quantized probabilities.
Feature design and ranking saw the corpus, so this is no independent
generalization test. Decoder choices and coefficients would need charging.

## Proof scope

Gradient.lean verifies the formal first and second derivative algebra of the
log normalizer, the summed gradient, curvature bounds, integer quadratic
minimization, conditional descent, likelihood composition, overhead threshold
and conditional insufficiency of a previous menu. It uses formal jets with
the exp and log derivative rules encoded algebraically. It does not derive
real analysis from limits or differentiate the rounded coder.
GradientPrices.lean checks the supplied steps, measured minimum and precise
162-byte overhead ceiling for joint. The data, floating-point operations,
compiler, labels and causal implementation are external evidence.

# Quantized residual correction for Calgary

The minimum in this four-build experiment is **571,341 bytes**. The smallest
neural build costs 151 more bytes. Keep the existing predictor for this menu.

| Active readout weights | Predicted stream saving | Main bytes | Packed prefix | Whole ELF |
|---|---:|---:|---:|---:|
| Control | 0 | 496,418 | 13,209 | 571,341 |
| 16 | 158.73 | 496,260 | 13,581 | 571,555 |
| 4 | 118.61 | 496,296 | 13,482 | 571,492 |
| 1 | 6.83 | 496,411 | 13,383 | 571,508 |

Each row includes 1,004 loader bytes, 85 mask digits, 4,573 line-break
bytes, 37,781 seismic bytes, 18,275 picture bytes and a four-byte deduction
for the implicit zero suffix. The packed prefix charges the compiled
neural code, constants, weights and seismic headers. Zero-initialized
context storage uses up to 4 MiB of working memory. No trace is shipped.

## Model and finite search

1. A sparse nonlinear layer reads up to twelve hashed history contexts
   and four exponential averages. Hidden projections are fixed. Only
   the readout is trained. The score is a signed byte dot product divided
   by 256 and squashed with x / sqrt(1+x²). The probability update adds
   p(1−p) times that bounded score. This is an independent small model
   inspired by Immediata's predictor.
2. Cells accumulate discounted signed errors and Bernoulli variances.
   The current label enters state after forecasting. Known obj2 decisions
   update history but contribute no coding loss. Features use the base
   forecast so that all menus can share a frozen teacher.
3. For the active decisions, accumulate g = Σ(y−p)h and H = Σp(1−p)hhᵀ
   at zero correction. Solve (H+4I)w = g in double precision. The estimated
   byte gain uses the unregularized quadratic at rounded weights. This is
   an in-sample screen. There is no held-out generalization claim.
4. Distill the fitted logits by projecting onto smaller subspaces using
   H as the metric and the same ridge. Starting with four contexts plus
   the averages, or the averages alone, greedily remove the lowest-cost
   unit until four or one remain. Use the active context count in both
   encoder and reader. Removing cells can change hash collisions, so
   exact recoding is required after projection.
5. Recode all three proposals and select by total linked file length.
   Even the one-weight model pays for its compiled generic loop. The
   certificate excludes other feature banks, widths, coefficients,
   pruning orders and compiler choices.

## Reproduce

From research/shortest_x86, use Lean 4.19, Python with NumPy, GNU C++
and Linux x86-64. The audit uses the stored gradient and curvature matrix.

```sh
lean -DwarningAsError=true neural/Correction.lean
python3 -m unittest neural.test_neural
python3 frontier_cli.py neural NEW_DIR CACHE EVENTS CALGARY B0_IMAGE DIGITS
```

CACHE holds the pinned signals and levels from the distillation experiment.
EVENTS is the line-break event file from stream_attack. B0_IMAGE is its
baseline inner ELF. DIGITS is the 104-byte mask file from fork/jump/packed3.
The benchmark verifies these inputs, regenerates the teacher, builds the
control and writes best.run, matrix and result.json. The four candidates
use the precision experiment's loader template and the context-rank masks.
The rebuilt control has a different outer digest from PR 78 but hands off
the byte-identical inner program. All four loader handoffs are checked.
The full model is rebuilt a second time. Cached replays compare both the
winner and full model to the entire manifest-verified concatenation. Every
neural stream also passes independent interval decoding of its coded bits.

Lean covers clipping, abstract nonlinear readout pruning, causal state,
a scaled probability bound, scalar curvature and projection identities,
break-even pricing and the supplied finite prices. The floating-point fit,
compiler, trace, binary execution and ties to those prices are empirical.

## CPU accounting

The search, four linked builds, interval checks, loader handoffs and
selected cached replay used 314.674495 CPU seconds, including 20.309736
for fitting and 116.439628 for the selected replay. A separately metered
repeat build and cached replay of the full network used 524.253500 CPU
seconds, including 455.627990 for replay. Their total is 838.927995 CPU
seconds. The two runs overlapped, so their wall times are not additive.
The validation used a separate working directory. The CLI runs the same
stages consecutively. Peak single-process RSS was 601,600 KiB.

Earlier setup, control, fitting and replay probes consumed an additional
19.255794, 16.258295, 21.978439 and 150.612759 CPU seconds respectively.
Including those probes gives 1,047.033282 measured CPU seconds. These
numbers exclude historical cache generation, development, tests and
proof checking. No fresh uncached standalone decode was timed.

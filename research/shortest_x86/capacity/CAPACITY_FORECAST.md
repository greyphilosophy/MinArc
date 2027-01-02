# Can 16 and 32 active experts forecast 48 and 64?

Recheck the reports with Lean 4.19.0. Supply book1 to regenerate the
instrumented observations on Linux x86-64 with GCC 14.2.0.

```sh
python -m research.shortest_x86.capacity.capacity_forecast
python -m research.shortest_x86.capacity.capacity_forecast /tmp/cal/book1
python -m unittest research.shortest_x86.capacity.test_capacity_forecast
```

## Retrospective validation

Fit D(k) = a + b/k to complete ELF sizes at width 30 for k = 16 and 32.
The inputs were already published, so this is a retrospective split by
capacity for fitting, not a blind experiment. Keep each bank count fixed
and separately take the minimum at each K. The reference forecast repeats
the 32-active price. Errors below are absolute bytes. The report stores
sixths of a byte for exact arithmetic.

| Banks | 48 curve | 48 reference | 64 curve | 64 reference |
|---|---:|---:|---:|---:|
| Best at each K | 194.33 | 44 | 292.50 | 65 |
| 1 | 23.33 | 88 | 26 | 141 |
| 2 | 304.67 | 44 | 458 | 65 |
| 4 | 327 | 241 | 562 | 290 |
| 8 | 295 | 441 | 428 | 676 |

For the best-price series the predictions are 239567.67 and 239448.5
against 239762 and 239741. The curve overstates the gain in both cases.
Keeping two banks fixed also fails. The evidence does not support using
this curve to eliminate larger candidates or estimate a 512-wide result.

## Scope of the seven proof components

1. Compare an extra expert with the current mean by cross multiplication.
   Compare cumulative ideal likelihoods with common per-step denominators
   by scaling by two to the power of the overhead in bits. Finite coder
   rounding and a changed training trajectory require actual replay.
2. Expand squared aggregate residual into diagonal and ordered cross terms.
   In the trace each logical lane is centered over time. D sums its centered
   squares over lanes and A sums the squared centered ensemble totals.
   Pooled correlation is (A/D−1)/63, a ratio of average covariance to
   average variance. Effective count 64D/A describes variance of averaging
   relative to a random lane. It is not a count of useful experts.
3. Duplicating a mean leaves it unchanged. Bound the change when the
   incoming prediction has bounded deviation. The trace also counts
   unanimous quantized predictions and compares the shared 56 with all
   64 on the same trajectory, using ideal bit loss before coder rounding.
4. Multiplying by unchanged positive likelihood factors preserves strict
   order. Measure the last output-vector update at its next reuse using
   the current hidden state and prior. Each comparison is local to one
   physical expert and bit-tree node. The summed losses count overlapping
   expert predictions and cannot be read as archive savings. Steering
   reversals count sign changes versus the unsteered error.
5. A minimum per-group visit count limits disjoint specializations. Shared
   expert visits overlap and cannot be treated as disjoint samples.
6. Prove a joint minimum over measured active-count and width cells.
   Combine the sparse grid with the seven additional widths at dense 32.
   The overlap at dense 32×30 is counted once. The cell list preserves
   sparse grid order, then nonlinear report order. No missing cross
   combinations are imputed.
7. Safe stopping needs a lower bound on every unseen price. Irrevocably
   emitted bytes plus four termination bytes and a proved reader floor
   can reject one running candidate. A separately terminated prefix or
   a fitted curve cannot supply this guarantee.

Lean checks the integer identities and supplied price witnesses. The
floating-point counters, coverage of the empirical reports and compiled
code are outside the proof. Only the encoder uses CAPACITY_TRACE.

## Observations on the 72-available, 64-active winner

The instrumented 237589-byte packet matched the tail of the previously
verified executable byte for byte. Among 6150168 predictions, 1047598
(17.03%) had identical quantized probabilities across all lanes. The
pooled correlation was 0.878815 and the variance-equivalent count 1.13545.
All experts predict the same bit, so common outcome noise contributes
to this high correlation. Including the private eight reduced ideal loss
by 8006.62 bits relative to using the shared predictions alone. This
frozen-trajectory comparison does not price an independently trained
56-expert reader.

Of 393603536 previous updates revisited, 33.31% improved the next local
probability, 22.99% hurt it and 43.70% tied. The aggregate local loss
fell by 27087.89 bits. No steering sign reversals occurred. At 15/16
the steered residual uses a convex combination of valid probabilities,
so a reversal would be unexpected. No safe stopping floor above the
239741-byte incumbent was established for unseen architectures.

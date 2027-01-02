# Learning saturation on raw book1

Run from the project root with NumPy, GCC 14.2 and binutils 2.44 on Linux x86-64.

    OPENBLAS_NUM_THREADS=1 python -m research.shortest_x86.capacity.saturation /path/to/book1 --jobs 4
    python -m unittest research.shortest_x86.capacity.test_saturation
    lean research/shortest_x86/capacity/Saturation.lean

The opt-in experiment retains the baseline reader when SAT_BLOCK is zero.
Each plan lists expert count, maximum width, output rate numerator,
differentiation mask, block size and rule. The 4×256 model matches the
continuous width study. The 32×27 model uses the differentiated champion.
No external model or stored switch decisions are used during recovery.

## Signals

For 4×256 only, sample every 64th byte across 24 equal-length sections
(up to rounding). Measure RMS hidden update signal before the squash
derivative, cosine between adjacent section mean update vectors, mean
per-expert covariance participation ratio and mean absolute off-diagonal
neuron correlation. The rank proxy uses centered hidden activations.
For every bit compare the current prediction with a frozen copy of the
output weights from the section start and with the first quarter of the
coordinates alone. Both probes reuse the current full hidden state.
Divide log-loss savings by output weight updates or by omitted dimensions
respectively. These are conditional diagnostics, not isolated retrainings.
Mean bit log loss tracks residual coding uncertainty rather than exact entropy.

Each single-feature linear fit uses signals in sections 2–7 to forecast
the independent width-64 versus width-256 emitted-byte gap in sections
3–8. Test on 9–24 with no refitting. Regret counts bytes over the better
of those two streams, with no routing charge. The linear tests are exploratory
because the prior width study already exposed these sections. The short
initial training window contains no late narrow wins.

## Reader

The sign rule sums the reduction in squared error from adding the tail
over full-width predictions after decoding. The decay rule (True) compares
the block score with 80% of a peak decayed by 5% per block. Narrow blocks
freeze tail state and weights except for an initial one-eighth full-width
probe. Probe scores are multiplied by eight for the decay rule. The width
change applies to the next block. Rule 2 forces narrowing after halfway.
Rule 3 alternates, exercising reactivation. W and N in the ledger are
encoder-only next-block diagnostics. Full storage stays allocated.

The Lean checks cover the squared-error identity, bounds and probe rule.
Floating point, training and recovery are checked experimentally. Every
plan prices three complete ELF builds, including all reader code, padding,
framing and arithmetic termination. The smallest per plan must recover
the entire file in an empty directory with no input. Timings under concurrent
load are diagnostic only.

## Results

All eight adaptive runs stayed wide. The sign controller added 304 bytes
on 4×256 and 320 on 32×27, with no stream saving. Forcing the halfway
contraction added 1,158 and 3,105 arithmetic bytes respectively. Alternation
added 278 and 2,312. The differentiated 244,494-byte control remained
smallest. Avoid treating a separately trained narrow model as equivalent
to a prefix of an already trained wide model.

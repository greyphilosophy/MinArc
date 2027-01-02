# Does temporary training change later predictions?

Run from the repository root on Linux x86-64 with GCC 14.2, binutils
2.44 and Lean 4.19.

    python -m research.shortest_x86.capacity.guidance /path/to/book1 --jobs 5
    python -m unittest research.shortest_x86.capacity.test_guidance

The permanent 32×27 model uses differentiation mask 12 and rate 7/64.
All coded probabilities are permanent predictions. During the first one,
two or three quarters (or throughout for the matched control), alter only
training. Each quarter except the last contains floor(length/4) bytes.

* Ensemble replaces the individual error y-p with 0.75(y-p)+0.25(y-q)
  where q is the mean prediction. This reduces the penalty for disagreement.
* Decay multiplies each visited output weight by 0.9999 before its update.
* Fast and slow change the output rate to 9/64 or 5/64.
* Teacher adds half the difference between the corrected and permanent
  predictions to the individual update error. The temporary residual heads
  learn at 4/512 and never supply the arithmetic coder's probability.
* Coupling mixes one eighth of each paired expert's hidden update signal
  into the other. This preserves their sum before activation derivatives.

The remaining suffix uses the matched permanent rule. Ensemble_fast keeps
the ensemble error mixture throughout and changes only the rate to 9/64
during guidance. Compare this variant with always-on ensemble to isolate
the effect of the temporary rate change. Per-quarter
loss_bits are sums of negative log2 of quantized probabilities assigned to
actual bits. They are encoder-only diagnostics. The suffix advantage in
byte equivalents is the control suffix loss minus guided suffix loss,
divided by eight. This avoids attributing buffered range-coder bytes to
the wrong period. File prices use actual terminated streams and complete
static ELFs. Writable memory includes the output buffer and any retired
state. No diagnostic data is needed by the reader.

The Lean checker covers every plan and three build prices per plan. It
proves equal states give equal suffix loss for a deterministic continuation,
plus an accounting identity and the exact pair-mixing identity. The claims
about real arithmetic and executable recovery rely on external measurements.
The control, cheapest temporary schedule per rule and cheapest always-on
build are executed in empty directories with no input and empty environment.

## book1

| Policy | Stream | Reader | Complete bytes |
|---|---:|---:|---:|
| Prior control | 242654 | 1840 | 244494 |
| Ensemble throughout | 242153 | 1888 | 244041 |
| Ensemble with fast first quarter | 241929 | 1920 | 243849 |

Comparing the last two rows holds the permanent update rule constant.
The temporary rate boost saved approximately 86.98 byte-equivalents in
the first quarter and 68.83, 39.41 and 29.01 in the remaining quarters.
It cost 32 reader bytes. Keeping both changes active throughout instead
produced 244099 bytes. The temporary residual teacher alone did improve
later predictive loss but did not repay the extra code.

The combined rule was added after inspecting the individual results.
This is an exploratory within-document comparison, not a prediction of
transfer to other files. The minimum concerns 29 schedules and three
compiler options per schedule. Embedded positions use floor(length/4).

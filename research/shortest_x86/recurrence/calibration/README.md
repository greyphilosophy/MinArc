# Screening periodic corrections on full Calgary

The combined screen kept the **570,198-byte** control. The closest new
program, mixer m5, cost 570,210 bytes. The filter with the best full-trace
score (f206) actually removed five arithmetic bytes, but added 153 packed
bytes. Its final executable grew by 148 bytes.

## How the screen works

* Divide each of the twelve streams of main predictions into four quarters.
  Score the middle 10,920 decisions of each quarter after 8,192 unscored
  warmup decisions. This covers 48 disjoint windows, 524,160 scored and
  393,216 warmup decisions. The other Calgary data is still charged in the ELF.
  Each panel combines one quarter from every stream. Expand each window's
  bit saving by the stream length divided by the window length and divide
  by eight to obtain projected bytes.
* The first trial restarted all adaptive state at every window. That
  exaggerated gains. The revised filter carries its weights across the gaps
  and refreshes short histories during warmup. The ten mixer alternatives
  and their paired control still restart together at each window. Their
  causal teacher and PPM inputs come from continuous, hash-checked traces.
* Compute the mean of four panels and subtract the largest absolute
  deviation from that mean. This score cannot exceed any of the four
  observations. It is a sensitivity penalty with no statistical coverage
  guarantee. A positive score is required after subtracting the projected
  packed-reader increase. The incumbent wins ties.
* Compile the reader against the original main length in the incumbent
  column layout. Pack it and discard the estimate image without executing
  it. The real stream can change immediates and packing. Only complete
  recoded images enter the final size comparison.

The old prefix losses come from the [PR 128 ledgers](../evidence). They
are scaled from 524,288 decisions to the full trace. The shortlist is
the union of the top three filters by prefix, panel mean and penalized
score, including both reset and carry experiments. This gives thirteen
distinct filters plus all ten mixer alternatives. Selection reads no
full-trace evaluation scores or final build prices. The carry variant
was developed after observing reset errors on Calgary, so this is an
in-sample comparison.

## What changed

The reference for the following estimates is the continuous ideal log
loss difference across all 18,022,496 decisions, before packing. Of 432
filters, 82 had a positive saving. The largest was only 5.226 bytes.
The full arithmetic coder skips 8,064 implied decisions, and rounding
can change the actual stream length.

| Estimate | Mean absolute error, bytes | Predicted gains | False positives | True positives |
|---|---:|---:|---:|---:|
| Prefix | 63.92 | 188 | 106 | 82 |
| Stratified with resets | 74.40 | 277 | 202 | 75 |
| Resets with uncertainty penalty | 54.45 | 17 | 14 | 3 |
| Stratified with carried weights | 36.56 | 138 | 78 | 60 |
| Carried weights with penalty | 60.42 | 5 | 3 | 2 |

Use the carried mean as the point estimate. The penalty trades recall
for fewer false positives. It missed 80 of 82 positive ideal savings
and was below or equal to the realized saving for just 371 of 432 filters.
It cannot safely exclude a program from an optimality proof.

| Ranking rule | Filter choice | Extra ELF bytes | Mixer choice | Extra ELF bytes |
|---|---|---:|---|---:|
| Prefix only | f420 | 366 | m7 | 36 |
| Carried mean, paired resets for mixers | f208 | 163 | control | 0 |
| With uncertainty penalty | f379 | 164 | control | 0 |
| Prefix plus reader cost | control | 0 | control | 0 |
| Mean plus reader cost | control | 0 | control | 0 |
| All three | control | 0 | control | 0 |

These are single-choice comparisons in the same column layout. PR 128
also included a later full-trace round and retained the incumbent.
Early packed size had mean absolute error 2.43 bytes and maximum error
10 across the 23 prospective challengers. Charging overhead alone was
enough to avoid a loss on this set.

## Exact evaluation

After ranking, bench adds the highest continuous-score filter as a
hindsight diagnostic. It cannot affect the prior picks. The 25 models
including the unchanged control were linked in two layouts. Each build
charges the actual main and packed lengths plus 37,467 seismic, 4,573
break, 18,249 picture and 1,080 loader and mask bytes. No shared decoder,
selector or cache is required at extraction. Every model underwent
arithmetic readback and both images passed loader handoff. All four
images of the two joint mixer routes matched the earlier hashes. Only
the minimum has standalone replay evidence.

[Screening.lean](Screening.lean) checks constant-rate expansion,
additive error, window bounds, the panel penalty, exact price accounting,
a conditional gain test and incumbent retention. [Prices.lean](Prices.lean)
checks the attained minimum over 50 measured prices. The audit checks the
connection to the ledgers. Neither a full-trace estimate nor a screening
rejection proves an executable size bound. Compilation, floating point,
the native replay and unbuilt programs are outside the Lean proof.

## Reproduce

Run on Linux x86-64 with GCC 14.2, Python 3.12 and Lean 4.19. Use the
PR 126 ELF as INCUMBENT, its pinned 576,719,872-byte teacher trace as
SIGNALS and all fourteen original files as CALGARY. Each output directory
must be fresh and private. The command runs the pinned seed. The two
build modes also execute the selected ELF.

```sh
python3 -m optimization.x86 calibration audit
python3 -m optimization.x86 calibration prescreen RANK INCUMBENT SIGNALS
python3 -m optimization.x86 calibration screen CHECK INCUMBENT SIGNALS CALGARY --cache RANK
python3 -m optimization.x86 calibration bench ALL INCUMBENT SIGNALS CALGARY --cache RANK
python3 -m unittest research.shortest_x86.recurrence.calibration.test_calibration
lean -DwarningAsError=true research/shortest_x86/recurrence/calibration/Screening.lean
lean -DwarningAsError=true research/shortest_x86/recurrence/calibration/Prices.lean
```

Prescreen ranks only. Screen prices the control and at most one
challenger. Bench runs the entire comparison and writes a fresh Lean
price witness. Omit the optional cache to regenerate the forecast and
PPM levels. Audit checks the committed experiment without private files.

## Measured costs and standalone verification

| Stage | CPU seconds |
|---|---:|
| Regenerate reference forecast and PPM cache | 176.235 |
| Reset filters, mixer windows and carry filters | 58.841 |
| Two early packing batches | 107.218 |
| Ranking decisions | 0.053 |
| Continuous evaluation of all filters | 300.436 |
| Control and initial filter builds | 84.694 |
| Ten mixer builds in both layouts | 432.675 |
| Additional filter builds including the hindsight check | 134.127 |
| Standalone execution and file checks | 1194.243 |
| Primary experiment | 2488.523 |
| Separate cached repeat of screening | 199.553 |
| **Overall** | **2688.076** |

The [receipts](evidence) include parent and waited child CPU. Stage wall
times overlap. The primary ranking itself consumed 166.112 CPU seconds
after cache preparation. The independent cached run repeated the reset
and carry stages in two batches, checked matching forecasts, estimates,
prices and decisions, and took 266.190 wall seconds. Use the repeat
cost separately from the primary run. Build ledgers already include
compilation, arithmetic encoding and readback, linking, packing and
handoff. Costs exclude acquiring inputs, earlier PR 128 prefix results,
development, ordinary regression tests, Lean and CI.

The original seed was replayed concurrently with the search. The
rebuilt minimum matched it byte for byte. With an empty working
directory and environment, /dev/null input and no ancillary files,
it returned zero, emitted no stderr and reproduced all 3,141,622 bytes
in manifest order. The verifier compared stdout to all 14 originals
after checking each file hash. Elapsed time was 1,276.083 seconds.
Peak child RSS was 757,400 KiB during replay and 181,248 KiB during
cache capture. Peaks are per process, not a sum over concurrent jobs.

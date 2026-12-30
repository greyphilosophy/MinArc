# Prediction-error discovery in the compact switching reader

This is an opt-in Linux x86-64 experiment on the existing OCSW reader.
From the repository root use Python 3.12, GCC/G++ 14.2 with OpenMP and
zlib headers, GNU ld 2.44 and Lean 4.19.0. Run only trusted images.

```sh
lean -DwarningAsError=true research/discovery/SwitchError.lean
python3 -m unittest research.discovery.test_switch_error research.discovery.test_feedback research.discovery.test_ops test_sfx.SFX.test_selection
python3 minarc.py discover /path/to/calgary new.run --tune-switch-errors > run.json
./new.run > recovered.bin
```

Use a fresh output name. A single file works too. A directory means the
14 files in research/calgary.sha256 order. The output is the concatenated
stream. The ELF contains neither a directory extractor nor filenames. The
optional MFD1 table would add 143 bytes for this corpus. Use the default
one extraction worker on memory-constrained systems. Each full Calgary
reader needs about 690 MiB resident. The encoder also needs scratch space
for 64 trace bytes per input byte (201,063,808 bytes here) plus the trial
streams, images and intermediate files. `--switch-errors` stops after the
six primary candidates. Existing default compression is unchanged.

## Method

1. Fit an ordinary switching packet using all five grids. During verified
   native decoding record the selected 30-bit probability, forecast ID and
   observed bit. Fix the winning grid, switches and guidance for every
   experiment. An unchanged predictor path must reproduce the complete
   compact packet byte for byte.
2. Build parity tests on previous MAP errors. Bit zero is the latest error.
   Every test includes bit zero plus two or three of positions
   1,2,3,4,7,8,15,16,23,24,31. Score 220 masks on every 32nd byte, using the
   true preceding 32 errors. For each parity group sum (observed errors
   minus predicted errors) squared *after* summing the differences, divided
   by 16 plus the sum of Bernoulli variances. Rank by the sum of the two
   group scores. This is a screening heuristic. Only the leaders are coded.
3. Train by predicted side, logarithmic confidence bucket, bit position and
   a joint key of up to three parity tests. A stage scales the probability
   of error by (prior + observed)/(prior + expected), with both counts
   in 1/65536 units and the prior scaled accordingly. Clip to the interior
   and within rounding of half to twice the original error probability.
   Halve the counters at the visit limit. A second stage can repeat the
   operation on the corrected forecast using its own error history.
4. The compact reader calculates the same forecast, decodes the original
   bit and updates every stage. Corrections persist through arithmetic
   restarts. Base OCSW training still uses the decoded bit and uncorrected
   internal forecasts. The additional state reserves two stages of 2,048
   bins of three 32-bit counters each, plus history and bookkeeping in BSS.
   The masks, depth and calibration are compiled into the measured ELF.
5. Estimate downstream effects by measuring second-window ideal bit cost
   with carried versus reset correction state. Sample one of every eight
   consecutive pairs of 8 KiB windows and scale by the suffix decision
   count. Compare with all pairs. Only the correction state resets for
   this diagnostic. The base state always comes from the original trace.
   Neither reset diagnostic is a continuous-stream size prediction. Keep
   every shortlisted candidate through actual coding and linking.

The calibration sweep prices the leading single mask and the joint model
at priors 4, 8, 16, 32, 64 and visit limits 4096, 16384, 32768. The
default (16, 4096) is already in the six-way comparison. This gives 28
additional images. Each includes header, code, static data, alignment,
fitted configuration, guidance, arithmetic stream, closing bits, selectors,
guard and byte padding. No search tables, proof logs or trace are shipped.

## Correctness and scope

SwitchError.lean checks the support count, the vanishing condition, joint
key decoding, recursive probability bounds, correction history count,
preservation of base updates, a signed sampling error identity, framing
and the minimum of the 34 recorded byte totals. The scores and native
compiler are outside the proof. The minimum is conditional on the measured
ledger, fixed OCSW schedule, selected masks and tested settings. Calgary
was used for development. The results do not establish a global minimum
or generalization to unseen files.

The Python reference checks 96,394 outputs of the compiled correction
including ties, boundary probabilities and aging. The full trace replay
reads only the forecast and selector before decoding each bit, checks the
outcome afterwards, and compares every reconstructed byte with the input.
It verifies arithmetic streams. Independent ELF execution additionally
checks generation of the forecasts without any trace.

## Calgary measurements

One 3,141,622-byte development stream. The final model used masks 21, 11
and 19. Reading lag 1 as the most recent decision, these XOR tests cover
{1,3,5}, {1,2,4} and {1,2,5}. The eight joint outcomes index separate
statistics. The winning prior was 32 and counts halved at 16,384 visits.
Its arithmetic stream saved 430 bytes. The extra 400 reader bytes left
30 bytes of net savings, about 0.00474% of the complete baseline.

| Reader | Stream | Configuration | Reader and ELF | Total | Δ vs control |
|---|---:|---:|---:|---:|---:|
| Original compact OCSW | 622961 | 107 | 9268 | 632336 | 0 |
| Lag 1 XOR lag 8 | 622617 | 107 | 9636 | 632360 | +24 |
| Higher order | 622624 | 107 | 9636 | 632367 | +31 |
| Joint | 622554 | 107 | 9668 | 632329 | −7 |
| Recursive single | 622746 | 107 | 9732 | 632585 | +249 |
| Recursive joint | 622721 | 107 | 9764 | 632592 | +256 |
| Tuned joint | 622531 | 107 | 9668 | 632306 | −30 |

The winning stream contains 4,979,565 arithmetic renormalization bits,
261 selector bits, 384 closing bits for 192 intervals, 32 lookahead bits
and 6 padding bits. Configuration consists of ten fitted bytes, 96 packed
guidance bytes and one grid ID. Width was 16,384. The ELF emits bytes to
stdout and uses no external program, trace, dictionary or metadata.
The winner's digest is
`abab6a474bf2609aed51a33f196c9c4dc358d8332b287bf783a49e2811890679`.

### What the sample predicts

The sample covered 3,145,728 of 25,132,976 decisions. A negative tail cost
means retaining correction state helped. For the untuned joint model the
sample predicted −213.00 bytes across second windows versus −197.88 in
the all-pairs check. The sampling test estimates carryover in an 8 KiB
horizon. Artificial resets can reverse the sign of the overall model gain.
For example, the all-pairs joint model was 757.88 ideal bytes worse than
the control with pair resets, yet its continuous arithmetic stream saved
407 bytes. Do not use this approximation as an exclusion certificate.

## CPU and validation ledger

Linux x86-64, shared host, user plus system seconds. Concurrent reader
jobs encountered memory pressure and SIGKILL. The ledger combines completed
stages using the same verified trace. Rerun streams and images matched
the earlier builds byte for byte. The supplied CLI defaults to one worker.
These timings do not establish a decoder speedup.

| Successful stage | CPU seconds |
|---|---:|
| Compiler and source validation | 6.459 |
| Fit, five grids and baseline packets | 93.387 |
| Native baseline replay and trace capture | 105.832 |
| Search compilation | 3.276 |
| Mask scoring, sampled and full paired diagnostics, six streams | 19.227 |
| Six primary ELF builds and input handling | 5.719 |
| Six standalone primary decodes | 918.334 |
| Sweep compiler, 28 additional streams and links | 59.061 |
| Trace verifier build and 34 replays | 42.613 |
| Final standalone replay, comparison and output | 136.845 |
| **Total** | **1390.753** |

Of the search time, 0.802 seconds went to the sampled diagnostic and
7.581 to its all-pairs counterpart (9.45× ratio). Continuous recoding
used 4.928 seconds. The six primary decode times in table order were
149.772, 142.710, 159.087, 138.931, 184.276 and 143.558 CPU seconds.
The fitted native pass peaked at 720,000 KiB for one child. A peak per
child does not give total concurrent memory.

Shell timings across the Calgary runs, including retries, repeated work
and process overhead, total 1,972.829 CPU seconds. The individual timed
commands used 205.786, 243.583, 59.177, 48.718, 596.424, 162.151, 477.311,
42.710 and 136.969 seconds. Some ran concurrently. No single uninterrupted
wall time was measured. The final Lean check used another 3.161 CPU seconds,
six unit tests 4.263, and two small CLI smoke tests 25.588 and 53.802.
Development edits and environment maintenance are outside these timings.

See [primary results](switching.json), [calibration sweep](calibration.json)
and [stream checks](replay.json). All 34 arithmetic streams matched the
3,141,622 original bytes using the trace. All six primary images and the
tuned winner ran independently. The final winner ran from / with an empty
environment. The other 27 calibration images were priced and their streams
checked using the trace. They were not individually executed.

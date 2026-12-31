# SPB1 in General

Use `bash core/build.sh` and `python3 research/bench_spatial.py /path/to/pic /tmp/new-output`
with a fresh directory. This isolates the new offers, framing each as a one-member
General archive and running the public decompressor in a separate process.
Normal `compress --spatial` also runs the existing portfolio, does a preliminary
geometry check and replays each strict improvement. Its cost depends on the
other options and is outside this isolated experiment.

## Five decisions

1. Rank lags by sampled XOR popcount per byte (equivalent to maximizing
   agreement for bipolar bits). The sampling step is 1 + floor(bytes / 32768).
2. Require a divisor of the member length, 2–8192 bytes per row, at least
   eight rows. General offers this for 4096 bytes through 8 MiB. No factor
   means no offer. Neither a filename nor a file signature supplies geometry.
3. Estimate binary conditional entropy for the four best lags and further lags within 1.4 times the best distance plus 0.01 using the
   previous bit and three bits above. Scale sampled bit costs by the step
   and add one raw row. Minimize this estimate, breaking ties by smaller
   width. This heuristic can miss a better width. On pic the estimated costs
   at 216, 432, 648 and 864 bytes were about 238875, 303892, 360438 and 378986 bits.
4. Generate causal rectangular and diagonal masks, run and transition
   features, a prior match and eight-row patch votes. Six adaptive weight
   banks mix the signals. A zero neighborhood has a separate estimator.
   Scan reflections are encoded in bits 0–1, learning shift in bits 2–3
   and calibration in bit 4. The reader uses integer arithmetic and the
   transmitted width. It never recomputes floating-point estimates.
5. Compare actual member bytes. Framing is constant, ties retain the
   incumbent. SPB1 stores magic, raw length, byte width, CRC32 (four bytes
   each), one mode byte and a terminated arithmetic stream. No external
   training data or side files. The enclosing archive adds 48 + 40 bytes.

## Scope

[Lean](Spatial.lean) proves the lag partition, factor coverage, width tradeoff
for integer bit estimates, causal offset bound, reflection involution,
and attainment and minimality of the finite price fold. The measured
instance uses the recorded stream lengths as premises. Floating-point
estimation, the native coder and measurements are outside the proof.
Byte equality is tested separately. This is a development input, with
profiles chosen after pilot runs. It cannot establish out-of-sample performance.

[Receipt](../evidence/spatial.json) records SHA-256, sizes, and elapsed pairs
[wall, user + system CPU] in seconds including children. Decode includes
the byte comparison. Peak KiB is the largest individual process high-water
mark, not aggregate simultaneous memory. Total includes all six offers,
replays and winner write, excluding receipt serialization. The stripped
helper (encoder and decoder together) costs 43,640 bytes on this build.
The Python driver grew 1,745 source bytes. Both are shared installed costs.
The archive alone requires the updated reader, Python runtime and system
libraries. Adding the helper alone does not make it self-extracting.

Separately, 20 development encodes logged 230.61 CPU seconds. Five pilot
builds used 68.05 CPU seconds and the final helper build used 5.73 CPU
seconds (12.92 wall). These exclude testing and infrastructure setup.
The [PAQ8PX reference](https://github.com/hxim/paq8px#calgary-corpus)
is the supplied 16,908-byte archive target, with no local timing comparison.

## Result on Calgary pic

All six inferred 1728 × 2376 and restored 513,216 bytes exactly.
Modes 5 and 21 tied at 19,363 stream + 17 packet + 88 framing = **19,468 bytes**,
2,560 above the target. The literal alternative costs 513,305. Mode 5 wins
by order. The isolated run used 83.83 encode + 87.07 decode CPU seconds,
170.93 CPU seconds including orchestration, 230.68 elapsed and 28 MiB
peak. Shell timing including Python startup and exit was 171.57 CPU and
232.10 elapsed. An earlier shortlist run (257.66 CPU, 315.11 elapsed)
gave byte-identical archives. The broader shortlist fixes synthetic cases
where multiples crowded out the fundamental width. Host load varied
substantially, so these timings should not be used to rank profiles.

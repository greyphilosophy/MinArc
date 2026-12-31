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
   and calibration in bit 4 for the original six modes. The reader uses integer arithmetic and the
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

[Original receipt](../evidence/spatial.json) records SHA-256, sizes, and elapsed pairs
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

## Original six-mode result on Calgary pic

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

## Adaptive pixel experts

Use the same command above to reproduce [the extended run](../evidence/pixel.json).
General retains the six old offers and adds two bottom-up offers. SPB1
mode bytes 32–39 select the extended decoder. Bits 0–1 still control
reflection, and bit 2 selects an expert update shift of 19 (clear) or 18
(set). The encoder compares 33 and 37. Older decoders reject these new
modes. The header length is unchanged. No input test in the codec uses a
filename, digest, expected dimensions or precomputed symbols.

* 32 additional contexts track seven path slopes, changes between rows,
  local dilation, erosion, majority and run lengths. Each of the 80 contexts
  yields a log count ratio and a bounded count difference.
* The existing strip matcher is supplemented by two patch shapes. Up to
  256 previous examples per neighbourhood vote according to Hamming
  distance. Both votes and nearest-class distance differences enter the
  predictor. Only decoded examples enter the rings.
* Ten categorical inputs select embedding vectors for a clipped 128-unit
  hidden layer with fixed signed readout. Its online update uses its own
  prediction error. The decoder initializes the same weights from seed 1.
* Twelve logistic predictors learn independently from 167 signals each.
  Global and neighbourhood-specific weights combine their predictions.
  Updates follow the arithmetic coding step. Flat zero areas retain the old
  shortcut. No fitted parameters or patch lists are sent.

The [Lean model](Spatial.lean) bounds the new paths and patch widths,
checks dot product ranges and clipping, proves the state update invariant
for equal prefixes and certifies the minimum over the eight measured
prices and literal. It assumes the recorded stream lengths and common
deterministic predictor and update functions. The C++ implementation is
tested by replay, outside the Lean proof.

### Development costs

Pilot encodes used a native-optimized build. Sizes below include the
17-byte packet prefix and exclude the 88-byte frame. These development
trials informed the deployed profiles and are outside the certificate.

| Trial | Packet bytes in trial order |
| --- | --- |
| Independent experts, four rates | 19030, 19057, 19238, 19405 |
| Extended geometry | 18765 |
| Geometry and patch rings | 18712, 18897 |
| Added hidden layer | 18478, 18688 |
| Slower combiner and layer updates | 25108, 23084 |

The eleven pilot encodes consumed 361.76 CPU seconds. Five pilot builds
used 121.09 CPU seconds. Building the release helper used 13.00 CPU
seconds (13.04 elapsed). It occupies 64,120 bytes on this host, up
20,480. This one-time installation increase exceeds the savings on one
image. The inherited Python driver, runtime and system libraries are
still required. No decoder bytes are counted as part of an archive.

### Eight-mode result on Calgary pic

All eight reconstructed the input exactly through the public decoder.
The first six archives matched their original bytes. Mode 33 won at
18,461 stream + 17 packet + 88 framing = **18,566 bytes**. This saves
902 bytes and trails PAQ8PX's supplied 16,908 by 1,658. The
[forum breakdown](https://encode.su/threads/4634-Calgary-challenge?mode=hybrid)
reports 14,794 for pic and lists shared decoder and framing separately.
No competing encoder was timed here.

Encoding all eight took 150.50 CPU seconds and replay took 207.10.
The two new modes accounted for 157.81 CPU seconds combined. End to end,
the isolated benchmark used 357.91 CPU seconds and 359.35 elapsed
including startup and exit. Peak process RSS was 45,196 KiB. The Python
driver grew eight source bytes. The nine dispatch, geometry and packet
tests used another 101.54 CPU seconds and peaked at 73,740 KiB in an
edge-case decoder. The receipt test ran separately. The final Lean check
used 7.99 CPU seconds. These measurements exclude the rest of the General
portfolio, CI and environment setup. They are specific to this shared host.

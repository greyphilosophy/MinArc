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

## Online symbol discovery in General

Use `python3 minarc.py compress INPUT OUTPUT --spatial` after rebuilding.
The initial symbol competition retained all eight earlier packets and adds modes
45 and 41. The earlier measurements above are historical. Both new modes
use the existing 17-byte SPB1 prefix, including its one-byte selector.
Versions before this change reject modes above 39. The reader still
supports the old 0–39 range. New mode bytes 40–47 use the existing scan
reflection bits and 16 fractional bits for the expert and mixer weights.
Bit 2 disables symbol evidence so the two offers differ only in that
evidence. Expert and combiner update shifts are 16 and 17 respectively.

Inspired by symbol dictionaries in [ITU-T T.88](https://www.itu.int/rec/T-REC-T.88),
this independent implementation uses its own arithmetic stream and
requires no JBIG2 library. It does not emit JBIG2 files.

1. At a row boundary, join ink pixels to their left and three upper
   neighbours. Keep partial 8-connected components for the next row.
   When a component leaves the active row, normalize its bounding box
   and insert it into a cyclic dictionary of at most 2,048 examples.
   Shapes need at least six ink pixels and three rows. Bounds are
   48 columns and 40 rows. Oversized shapes keep only connectivity.
2. Compare the visible rows of a partial shape with the tops of stored
   symbols, aligning their first ink and testing nearby horizontal shifts.
   Discard distant matches using Hamming cost. Cap dictionary visits per
   row at 64 times the row width and retain up to 32 matches per shape.
3. Use the current row's already decoded left prefix to rescore candidates.
   Four signed features describe the vote and distance gap between classes.
   They enter the existing twelve predictors. The original pixel is always
   entropy coded. A false match can cost bits but cannot substitute a glyph.
   No dictionary, symbol IDs, dimensions unique to the corpus, file names
   or trained weights are built into the codec. Only the inferred width
   already in SPB1 is sent. The dictionary resets per member.

[Lean](Spatial.lean) models component union, shifts, prefix causality,
vote bounds, accumulator ranges and the finite minimum. It assumes measured
lengths. It does not verify the compiled codec. The executable checks
compare bytes after public decompression and pin earlier archive hashes.

### Reproduction and costs

Run `python3 research/bench_spatial.py /path/to/pic /tmp/fresh-directory`
for the [new receipt](../evidence/symbols.json). The [baseline](../evidence/symbols-before.json)
used commit 60588ba on this same host. Both runs used GCC 14.2.0,
`-std=c++17 -O3 -fopenmp -s`, zlib, one thread per codec and a single
8 MiB General chunk. The scope is the spatial competition plus literal.
Other General encoders and installation costs are separate. Receipt times
are [wall, CPU] seconds including subprocesses. Peak KiB is the largest
individual process high-water mark. Host load varied.

The helper grew from 64,120 to 88,704 bytes (+24,584 installed bytes).
The Python driver grew by 166 source bytes. Neither is charged per archive.
The original and updated helper builds consumed 8.09 and 17.55 CPU seconds.
Twelve exploratory encodes used another 438.96 CPU seconds plus 36.57
for their builds. These explored direction, learning rates and fixed-point
precision on pic itself, so this is a development result. Best packet
sizes in the three rounds were 18,085, 17,818 and 17,646 bytes before
the 88-byte outer overhead. Pilot results do not enter the certificate.

### Controls and review

`python3 research/check_symbols.py` produces the [controls](../evidence/symbol-controls.json).
They compare modes 33 and 41 with literal storage on 4,096-byte synthetic
inputs. These controls were separate from the pic tuning runs. For
expansion, the native packet is replayed directly because General refuses
oversize frames. Its listed total is the hypothetical framed size.
Both encoders restored every input exactly. These controls compare two
modes, not the entire portfolio.

| Input | Earlier 33 | New 41 | Minimum with literal |
| --- | ---: | ---: | ---: |
| Text | 162 | 161 | 161 |
| Binary | 335 | 336 | 335 |
| Mixed | 472 | 464 | 464 |
| Repetitive | 116 | 116 | 116 |
| Noise | 4214 | 4210 | 4185 |

Controls took 24.93 CPU seconds. Eleven local dispatch and spatial tests
excluding the receipt check took 60.22 CPU seconds. For a separate
randomized stress test use `g++ -Icore -O1 -fopenmp -fsanitize=address,undefined -fno-sanitize-recover=all research/symbol_check.cpp -o /tmp/symbol-check`.
Address and undefined-behaviour checks passed (10.50 CPU seconds for
replay, 11.48 for compilation). Leak detection was disabled on rerun
because LeakSanitizer could not run under the host tracer.

### Measured minimum on pic

| Configuration | Full bytes | Saving from previous row |
| --- | ---: | ---: |
| Earlier eight-mode minimum | 18,566 | |
| Higher precision and adjusted updates, no symbols | 18,151 | 415 |
| Same settings with online symbols | 17,734 | 417 |

The winner has 17,629 arithmetic bytes + 17 packet + 88 framing. The
dictionary learned 1,353 completed examples and contributed at 358,694
pixel positions. All ten archives restored 513,216 original bytes.
The earlier eight archives were byte-identical across builds. Lean checks
these ten prices and the 513,305-byte literal. The archive is 826 bytes
above the supplied 16,908 PAQ8PX target, which was not rerun.

| Same host | Encode CPU s | Decode CPU s | Full CPU s | Elapsed s | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior spatial search | 89.85 | 107.16 | 197.15 | 198.29 | 45,312 |
| Extended spatial search | 193.07 | 172.03 | 365.23 | 368.54 | 47,264 |
| Mode 41 alone | 35.94 | 31.33 | 67.27 | 67.83 | 47,264 |

Search totals include Python startup and exit, unlike the inner receipt.
All candidates are replayed here. Normal compression only replays strict
improvements. The two new offers consumed 118.79 CPU seconds combined.

## Distortion-tolerant symbols

Rebuild the reader before using the new `--spatial` offers. Modes 0–47
retain the prior bitstream. SPB1 modes 48–55 use bits 0 and 1 for
reflection as before. General tries two bottom-up variants after the ten
existing ones. Mode 53 uses the enhanced predictor with the rigid
dictionary. Mode 49 adds flexible alignment. The existing selector byte
pays for the mode. There is no separate displacement map, dictionary,
network checkpoint or training file.

### Matching rule

The rigid search supplies up to 32 horizontally registered candidates.
For each, the encoder and decoder compare the visible prefix under five
horizontal stroke operations. They can leave each row unchanged, expand
it one pixel in either direction, or erode it from either direction.
Changing stroke width costs three score units. A changed pixel costs
one unit at a contour and two if there is no corresponding ink at that
position or immediately to either side. These units rank hypotheses
and never enter the archive directly.

A dynamic program keeps three costs for each operation. One alignment
is straight. The other two allow one skipped or repeated scan line,
charging four units at the transition. Each displaced path can continue
at that offset or switch from the straight path. References outside the
glyph are blank. At most 480 next-row hypotheses are generated and at
most 64 retained. The decoded left prefix rescores them at each pixel.
The old vote remains available, and all pixels are coded individually.
Rigid shortlisting limits recall. This does not search arbitrary warps.

Both variants use 26 categorical inputs for the 128-unit online network,
including quantized symbol votes, overlapping strips and stroke changes.
A separate mixer context uses the signs of both votes, with zero for
abstention. The new update shift is 11. All selections depend on the
bitstream and decoded prefix. No filename, hash, fixed raster geometry
or corpus lookup participates in prediction.

### Verification and accounting

[Lean](Spatial.lean) proves the recurrence attains the least cost over
all permitted transition positions for a fixed stroke and offset. It
also bounds vote counts, mixer indices and accumulators. The archive
certificate compares measured lengths supplied as inputs. Native replay
checks reconstruction separately. Neither proof establishes global
optimality or correctness of the compiled implementation.

The [native test](../research/symbol_check.cpp) checks the dynamic
program against exhaustive split enumeration for all 40 supported heights,
five stroke operations and three offsets on deterministic random row pairs.
It also stress-tests component processing. Run from the repository root:

```sh
g++ -std=c++17 -Icore -O2 -fopenmp research/symbol_check.cpp -o /tmp/check-symbols
/tmp/check-symbols
lean -DwarningAsError=true proofs/Spatial.lean
python3 -m unittest test_spatial test_archive_dispatch
python3 research/bench_spatial.py /path/to/pic /tmp/fresh-distortion-directory
PYTHONPATH=research python3 -c 'from check_symbols import controls; import json; print(json.dumps(controls((41,53,49)),indent=2))'
```

[Release receipt](../evidence/distortion.json) and
[synthetic controls](../evidence/distortion-controls.json) use the same
timing conventions as above. GCC 14.2.0, C++17, -O3 -fopenmp -s,
one thread per codec, zlib, one 8 MiB General chunk. This is a spatial
competition, isolated from unrelated General encoders. The installed
helper grew from 88,704 to 96,896 bytes (+8,192). The Python mode list
grew by eight source bytes. The one-time release build used 14.41 CPU
seconds. The helper includes both encoder and decoder and depends on
the installed driver and runtime. These sizes are separate from per-file
framing.

The tuning input was pic itself. Seventeen native-optimized exploratory
encodes used 514.02 CPU seconds, with another 65.38 for builds including a
failed trial build. Pilot packet sizes before the 88-byte outer framing:

| Experiment | Packet bytes |
| --- | --- |
| Flexible votes | 17615 |
| Agreement mixing and update normalization variants | 17576, 17980, 18012, 18189 |
| Neural inputs and rate variants | 17434, 17409, 17475, 17433 |
| Local shifts and recency variants | 17396, 17389, 17391, 17387 |
| Overlapping strip variants | 17381, 17427, 17380, 17406 |

Pilot packets do not enter the archive minimum. The release keeps the
26-input variant with a single vertical transition and no recency discount.
The random component stress test passed ASan and UBSan with leak checking
disabled (9.51 CPU seconds build, 32.43 run). The independent exhaustive
comparison and stress test used 12.13 CPU seconds to build and 3.90 to run.

The five synthetic controls were held out of tuning. All fifteen packets
decoded exactly. The table compares the old symbol offer with the two
new offers and literal storage. Expansion is priced hypothetically with
the same framing and checked through native replay. Controls used 28.35
CPU seconds. The twelve dispatch and spatial tests excluding the final
price check took 106.60 CPU seconds.

| Input | Previous 41 | Rigid 53 | Flexible 49 | Minimum with literal |
| --- | ---: | ---: | ---: | ---: |
| Text | 161 | 161 | 161 | 161 |
| Binary | 336 | 336 | 336 | 336 |
| Mixed | 464 | 465 | 465 | 464 |
| Repetitive | 116 | 116 | 116 | 116 |
| Noise | 4210 | 4211 | 4211 | 4185 |

### Result on Calgary pic

All twelve public replays restored 513,216 bytes. All ten previous archives
were byte-identical. The minimum over those twelve prices and the literal
is 17,468 bytes, including 17,363 bytes of arithmetic stream, 17 packet
bytes and 88 outer bytes. No alignment decisions travel separately.

| Configuration | Archive bytes | Savings versus previous row |
| --- | ---: | ---: |
| Previous best | 17,734 | |
| Updated predictor with rigid symbols | 17,577 | 157 |
| Same predictor with distortion tolerance | 17,468 | 109 |

The matcher contributed at 358,694 positions from 1,353 completed symbols.
The result remains 560 bytes above the supplied PAQ8PX target of 16,908.
PAQ8PX was not rerun. The full spatial search with all twelve replays took
233.29 encode and 237.65 decode CPU seconds, 471.37 CPU and 475.89 wall
including startup and exit. Peak RSS was 50,624 KiB. The two new offers
accounted for 155.84 CPU seconds. The winning offer alone took 46.41 CPU
seconds to encode and 50.04 to replay. Host load varied, so these times
describe this run and are unsuitable for comparing CPU speed across builds.
The final Lean check used 10.14 CPU seconds. CI and host setup are excluded.

## Five pixel predictor experiments

The control is SPB1 mode 49. Use `--spatial` to include all six new offers
in General. The original twelve offers remain available, ordered before
the additions so ties preserve the incumbent. Modes 65, 66, 68, 72, 80
and 95 use the existing mode byte. Subtract 64 to get a five-bit mask.
All six use mode 49 for scan direction, symbol matching and neural
settings. The decoder rejects other new values. Older readers cannot
decode new offers. No input signature, expected stride, dimensions, file
name or training file is used to select the models.

| Mode | Change from 49 |
| --- | --- |
| 65 | Eight secondary probability maps interpolate logit corrections from two adjacent knots per context. |
| 66 | Four hashed neighbourhoods supply persistent matches. Each track stops on a mismatch, blank shortcut or row boundary. |
| 68 | Choose nonlocal horizontal and vertical lags from decaying ink autocorrelation peaks. Predict from the lag and its three preceding pixels. |
| 72 | Twelve context tables each provide a lifetime frequency and the deviation of a fast moving average from it. |
| 80 | Four tables predict from prior classification mistakes and nearby decoded pixels. |
| 95 | Enable all five. The last calibration map uses recent mistakes instead of neighbourhood ink. |

Only the sample history advances on blank shortcuts, with active matches
cleared. For nonblank pixels the mixer learns from its own uncalibrated
error and secondary maps learn from the final coded probability.
A first pilot with coarsely rounded feedback enlarged the combined
packet. Keeping extra fractional bits in the maps and separating the
updates improved it. No map contents or model weights are transmitted.
The ideas are motivated by [PAQ8PX v218](https://github.com/hxim/paq8px/tree/v218/src).
This is an independent implementation.

### Scope and reproduction

From the repository root after `bash core/build.sh`:

```sh
lean -DwarningAsError=true proofs/Spatial.lean
python3 -m unittest test_spatial test_archive_dispatch
g++ -std=c++17 -Icore -O1 -fopenmp -fsanitize=address,undefined -fno-sanitize-recover=all research/check_experts.cpp -o /tmp/check-experts
ASAN_OPTIONS=detect_leaks=0 /tmp/check-experts
python3 research/bench_experts.py /path/to/pic /tmp/new-experiment
PYTHONPATH=research python3 -c 'from check_symbols import controls; import json; print(json.dumps(controls((49,65,66,68,72,80,95)),indent=2))'
```

[Lean](Spatial.lean) checks bounded logit interpolation and knot indices,
match causality and reset, periodic lag access and decay, the slow/fast
count invariants, error-history indexing, selectors and finite minimum.
The proof uses measured arithmetic lengths. Native equivalence is checked
by independent public decoder replay and direct comparison. There is no
claim of optimality over all possible predictors or all 31 nonempty masks.

[Measurements](../evidence/experts.json) use GCC 14.2.0, C++17, -O3,
-fopenmp, -s and zlib. The benchmark uses three processes to run isolated
single-threaded offers on one 8 MiB General chunk. It replays every
candidate including losers. Timings are [elapsed, CPU] seconds including
child processes. Peak KiB is the maximum per-process resident set and
excludes simultaneous memory in other workers. The General CLI also runs
the unrelated incumbent portfolio and only replays strict improvements.
The costs reported here cover the spatial competition plus literal.
Concurrent load varied. Times are measurements of this run, not a speed
ranking. The installed encoder/reader grew from 96,896 to 113,280 bytes
and the Python source grew by 24 bytes. Shared runtime and library
dependencies remain necessary. No software distribution costs are
included in the per-file archive comparison.

The same pic served for development and measurement. Thirteen exploratory
encodes with native CPU optimization used 648.84 CPU seconds. Pilot
builds used 83.59 CPU seconds and the final helper build used 28.62.
Initial pilot packet sizes (mode order above, before outer framing) were
23738, 17329, 17370, 17298, 17471 and 23312. Revised calibration, error
and combined trials gave 17307, 17355 and 17201. Four combined update
rates gave 17474, 17178, 17156 and 17158. These trials are outside the
certificate. The sanitizer state test took 5.33 CPU seconds to compile
and 0.79 to run with leak checking disabled.

### Individual and joint results on Calgary pic

| Offer | Archive bytes | Saved vs 49 | Encode CPU s | Decode CPU s |
| --- | ---: | ---: | ---: | ---: |
| 65 calibration | 17,355 | 113 | 77.79 | 67.31 |
| 66 persistent matches | 17,417 | 51 | 49.36 | 61.27 |
| 68 periodic templates | 17,458 | 10 | 61.43 | 64.89 |
| 72 dual estimation | 17,386 | 82 | 70.65 | 46.90 |
| 80 error contexts | 17,443 | 25 | 73.45 | 52.89 |
| 95 all five | 17,244 | 224 | 67.37 | 51.62 |

The 281 bytes of individual savings exceed the joint gain by 57 bytes.
These are one-at-a-time additions to the same baseline. They do not
measure the marginal effect of removing each technique from mode 95.
The coded body costs 17,139 bytes and the unchanged packet header and
outer framing cost 17 and 88 bytes. Mode 95 requires no side files.

### External reference

The [reference measurements](../evidence/experts-paq.jsonl) used upstream
[PAQ8PX v218](https://github.com/hxim/paq8px/tree/a6e1bf1e1dca7964573fdca1c8d41814b3237521)
with no source changes. The stock filter recognizes this input by hash
and size. MinArc independently inferred 216 bytes per row from sampled
data. Matching archive sizes on this one input cannot establish
performance on unknown page images. The 818,096-byte stripped PAQ
executable was compiled with GCC 14.2, bundled zlib, -O2 -march=native
-DNDEBUG -fno-fast-math -ffp-contract=off -fno-rtti -std=gnu++17.
Reference build cost was 346.78 CPU seconds, 196.68 elapsed.
Use `python3 research/bench_reference.py /path/to/paq8px /path/to/pic`
to rerun. The input copy is removed before extraction. The reported peak
is the maximum child RSS so far including prior runs. No CPU speed ranking
is implied. These builds have different optimization flags and ran under
variable load on the same machine. No local -12L run was attempted
because its documented memory exceeds the host budget.

### End-to-end costs and controls

All 18 archives reconstructed all 513,216 bytes exactly. The twelve older
offers matched their original archive bytes. The certificate covers the
18 offers plus the 513,305-byte literal. Encoding the offers used
800.51 CPU seconds and decoding used 767.77. Including startup, exit
and orchestration the benchmark used 1,569.48 CPU seconds and 749.78
elapsed, with 60,116 KiB peak per process. The six additions used 744.92
CPU seconds in total. Mode 95 alone used 119.00 CPU seconds. The 13
dispatch and spatial tests excluding the receipt assertion used 252.29
CPU seconds. The receipt test took under 0.01 seconds in unittest and the
final Lean check used 9.29 CPU seconds. CI and host setup are separate.

[Controls](../evidence/expert-controls.json) were not used for tuning.
The 35 packets all replayed exactly, costing 159.98 CPU seconds. Columns
are framed byte prices, including hypothetical expansions for noise,
which were checked directly with the packet reader. The minimum includes
the literal. These controls compare only the named modes.

| Synthetic input | 49 | 65 | 66 | 68 | 72 | 80 | 95 | Minimum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Text | 161 | 160 | 161 | 161 | 160 | 161 | 160 | 160 |
| Binary | 336 | 332 | 333 | 331 | 336 | 333 | 325 | 325 |
| Mixed | 465 | 461 | 413 | 456 | 466 | 463 | 402 | 402 |
| Repetitive | 116 | 116 | 116 | 116 | 116 | 116 | 116 | 116 |
| Noise | 4211 | 4229 | 4211 | 4211 | 4211 | 4211 | 4229 | 4185 |

### Stock PAQ8PX results

Both reference archives extracted byte-identical copies. The complete
two-run harness used 947.20 CPU seconds and 1,208.88 wall seconds.

| Setting | Archive bytes | Encode CPU s | Decode CPU s | Peak KiB | MinArc excess bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| -8 | 16,907 | 98.67 | 121.40 | 1,029,112 | 337 |
| -8L | 16,908 | 364.90 | 361.93 | 1,048,556 | 336 |

## Guild route and confidence experiment

Run the following with an empty output path after building General.

```sh
python3 research/bench_experts.py /path/to/pic /tmp/spatial-offers
python3 research/bench_routes.py /path/to/pic
PYTHONPATH=research python3 -c 'from check_symbols import controls; print(controls((95,97,98,99)))'
python3 research/bench_reference.py /path/to/paq8px /path/to/pic
lean -DwarningAsError=true proofs/Spatial.lean
python3 -m unittest test_spatial test_archive_dispatch
```

The opt-in General spatial search also tries tag 0x02, a block exponent,
a one-byte opcode count, ASCII operations and a zlib stream. The frame
supplies the original length and both checksums. For exponents 12, 13,
14 and 23 every complete block undergoes the same program. The remaining
bytes pass through unchanged. The reader caps inflation at the announced
length plus one and rejects extra data. Older readers need an upgrade for
the new tag or SPB1 selectors. The Guild search in PR #127 is independent.

Gray, inverse Gray, fold and inverse fold have exponents 1, 7, 2 and 6
modulo eight. A plane gather with stride 2, 4 or 8 rotates the source
address right by 1, 2 or 3 bits. Combining these rotations modulo the block
exponent and commuting byte maps past them shortens the recipe. The
independent checker evaluates all 256 byte images and every address basis
bit, refusing unknown or history-dependent instructions. These reductions
save opcode bytes only. The best of the 43 [routes](../evidence/routes.json)
was 55,850 bytes. The eight-MiB block needed a larger input and is covered
by the regression test.

For the full neural input, features 7 and 14 have the same partition
up to a three-bit rotation. Cache their sum in table 14, retaining the
first component for independent saturation during training. The zero-slope
path supplies feature 15. These substitutions preserve all old predictions
and do not reduce the arithmetic body. They do not free a weight table.

Selectors 97–99 use mode 95's five experts. Zero votes abstain. On
disagreement mode 97 divides the two principal symbol logits by eight
and mode 98 divides all eight inputs by eight, truncating toward zero.
Mode 99 replaces two auxiliary coordinates with the half sum (attenuated
on disagreement) and half difference. All use the existing selector byte.
The encoder receives no dataset identity, hash, dimensions or model file.

| Mode | Arithmetic body | Archive | Change from 95 |
| --- | ---: | ---: | ---: |
| 95 | 17,139 | 17,244 | 0 |
| 97 | 17,127 | 17,232 | −12 |
| 98 | 17,120 | 17,225 | −19 |
| 99 | 17,145 | 17,250 | +6 |

The winner includes 17 SPB1 bytes and 88 General bytes. Even removing
both would leave a 213-byte gap to stock -8. Relative to the earlier
[verified v218 results](../evidence/experts-paq.jsonl), the complete archive
is 318 bytes larger than -8 and 317 larger than -8L. The v218 executable
is 818,096 bytes. These are archive comparisons using installed readers,
not standalone executables.

SpatialRoutes.certificate proves the minimum over 21 SPB1 packets,
43 route packets and the literal. The receipt test connects measured
prices to the proof. Lean models byte cycles, address permutations,
paired indices, independent clipping, the column path and vote rules.
It does not verify compiled code, zlib or the benchmark measurements.
The benchmark checks reconstruction separately. It excludes General's
other portfolios and the extra improvement replays of the full CLI.

The fresh [stock -7 run](../evidence/votes-paq.jsonl) extracted the
identical 513,216 bytes at 16,906 archive bytes, 319 fewer than mode 98.
It took 134.51 encode and 97.35 decode CPU seconds with 692,744 KiB peak.
Total harness CPU was 232.41 seconds, wall 330.08 seconds. Two fresh -8
attempts were killed during compression after a combined 101.20 CPU seconds
(126.35 elapsed). No score is attributed to either incomplete attempt.

The [20 control replays](../evidence/vote-controls.json) used 137.32 CPU
seconds (254.32 elapsed). Modes 95, 97, 98 and 99 tied on text, binary,
mixed and repeating inputs. Noise saved one byte with 98 or 99 but still
lost to the 4,185-byte literal. These are synthetic checks, not evidence
of general gains on unseen scanned pages.

### Measured cost

The [21 SPB1 offers](../evidence/votes.json) matched all 18 earlier
archive SHA-256 values. The public reader recovered every input byte.
The release harness used 2,012.01 CPU seconds (867.08 wall with three
workers), including 1,036.97 encoding and 974.40 decoding. The three new
modes account for 478.71 CPU seconds. Mode 98 used 77.72 encode and
75.24 decode CPU seconds. Peak individual process RSS was 60,420 KiB.
The installed native spatial executable grew from 113,280 to 117,376
bytes. Python, zlib and the toolchain remain shared dependencies.
The route harness used another 2.01 CPU seconds (2.42 wall, 19,896 KiB
peak). Timing pairs in the receipts are elapsed and CPU seconds.

Separate costs in CPU seconds were 46.30 for the release build, 25.75
for the native pilot build and 295.14 for its four encodes. The final
Lean check used 30.52, the local spatial and dispatch suite 405.31
and the receipt linkage check 0.30. Development retries, host setup,
repository operations and CI are outside these benchmark totals.

## Indexed partial shapes (mode 101)

This is an additive option under General's existing `--spatial`. It reserves
one previously rejected SPB1 selector, avoiding 97–99 used by the existing
vote models. Earlier readers reject 101. The legacy selector
list and its tie order are an unchanged prefix. On a tie General keeps its
incumbent. No tags, shape dictionaries or parameters are transmitted beyond
the existing mode byte. The implementation uses only raster history, learned
local statistics and the existing geometry estimate. Every bit still passes
through the arithmetic coder, including incorrect guesses.

### What changed

- The original connected-component and warp matchers remain available.
  Alongside them, align candidate fragments at the pixel being predicted.
  Index by four left bits, seven bits above and two from the next line up.
  The first left ink pixel or first ink row can start a fragment. It can
  acquire a label immediately after coding. It needn't wait for closure.
- For a blank band of one through seven rows in the 13-column window,
  index separately by gap length, six bits from the closest nonempty row
  and three left bits. This lets a dot, accent or other nearby mark inform
  a prediction without permanently joining the two shapes. A local gap
  is a heuristic. A connecting stroke could exist outside the window.
- Each of 11,776 lazy rings stores up to 64 prior fragments. Compare
  four Hamming costs on the last twelve left pixels, two 13×4 halves
  and a 7×8 central strip. Clip the window at both scanline edges. Add
  a pseudocount to each class, and give each neighbour weight
  `2^18 >> min(19,d)` for the first two distances or use floor(d/2)
  for the broader two. Supply a log vote, closest-class gap and
  reliability-weighted vote per distance. The largest possible allocation
  for ring contents is 11,776 × 64 × 32 bytes on this ABI, plus counters,
  directory and allocator overhead. There is no new search over all pairs
  of dictionary entries.
- For each metric, gap flag, magnitude bin and sign, keep correct and
  incorrect counts. Multiply the vote by (correct − wrong) / (total + 4)
  with signed division toward zero. This channel initially abstains. It
  may reverse direction. Halve counts at 256 observations. Zero votes
  do not train the reliability table. The original vote stays available.
- Mode 101 shares the 95 profile with expert and final mixer update
  shifts 17 and 20 instead of 16 and 17. The log votes, trust and nearest-class
  features occupy twelve otherwise zero inputs. Blank shortcuts remain
  intact. All new state resets at the start of the member.

### Reproduce

From the repository root with the pinned Lean version, GCC 14.2.0 and
zlib, use fresh output paths. This isolated replay uses one 513,216-byte
member with an 8 MiB chunk limit and one codec thread per worker. Set `PIC` to the raw input.

```sh
export OMP_NUM_THREADS=1
g++ -std=c++17 -O3 -fopenmp -s core/spatial.cpp -lz -o core/spatial
python3 research/bench_partial.py "$PIC" /tmp/partial-prices
python3 -c 'import sys; sys.path.insert(0,"research"); from check_symbols import controls; import json; print(json.dumps(controls((98,101)),indent=2))'
python3 -m unittest -v test_archive_dispatch test_spatial test_partial
lean -DwarningAsError=true proofs/Spatial.lean
g++ -std=c++17 -Icore -O1 -fopenmp -fsanitize=address,undefined -fno-sanitize-recover=all research/check_partial.cpp -o /tmp/check-partial
ASAN_OPTIONS=detect_leaks=0 /tmp/check-partial
g++ -Icore -std=c++17 -O3 -march=native -fopenmp research/partial_ablation.cpp -lz -o /tmp/partial-comparison
for trial in mixer covered fixed no-gap full; do
    /tmp/partial-comparison "$PIC" "$trial"
done
```

The comparison harness prints arithmetic body lengths only. Its alternative
models deliberately cannot emit SPB1 packets. The [release replay](../evidence/partial.json)
compares fresh archives with the [prior receipt](../evidence/votes.json).
Twenty historical SPB1 prices and all 43 [route prices](../evidence/routes.json)
are reused. The overlapping mode 98 archive must match SHA-256 exactly. All newly priced production packets
must survive public decompression and a byte comparison. The separate
[synthetic checks](../evidence/partial-controls.json) use the raw packet
reader when a frame expands past literal cost.

[Lean](Spatial.lean) proves causal tap bounds, one-run eligibility, disjoint
gap indices, bounded prefix history, distance and accumulator bounds,
reliability decay, confidence attenuation in magnitude, incumbent retention
and the minimum of the listed costs. The measured body lengths are inputs.
The proof does not verify the compiled program, the arithmetic coder, or
optimality across other widths, predictors or General portfolios. The
development page was used for tuning. The five synthetic controls were held
out of tuning. Neither demonstrates generalization to unseen page scans.

### Search, checks and the measured minimum

The [cost ledger](../evidence/partial-costs.json) records wall and CPU
seconds, process high-water marks in KiB, status and archive-equivalent
prices. The compiler and reader digests identify this build. CPU includes
child processes. Runs overlap on a shared host. Summing wall times would
overstate elapsed time. The early sanitizer entry subtracts the preceding
compiler's inherited child CPU and drops that inherited RSS value. The
second sanitizer run uses fresh counters. Failed exploratory Lean checks
and the initial red tests remain in the ledger. Repository setup, fixture
inspection, documentation, receipt aggregation and remote CI are outside
the measured jobs.

Twenty pilot encodes used `-march=native`. Their full prices include an
88-byte allowance for outer framing, with no deployment claim for the
diagnostic bitstreams. The first fragment attempt reached 17,265 bytes,
21 worse than 95. Experiments varied expert, hidden layer, final mixer
and calibration updates, precision, fragment magnitude, hidden features
and transposed scan directions. The general-purpose release build uses
no CPU-specific code-generation flags. The best pilot used half-size
fragment features and expert/mixer shifts 17/20.

In the preliminary 17/19 profile, masking the new evidence gave the
following prices including framing. To reproduce *these diagnostic runs*
use 19 in place of 20 for the partial mode's `mixShift` in a temporary
checkout and compile the comparison harness there. The final 17/20
profile is the only new public format. The preliminary 101 packet was
local to development, is incompatible with that final format and is not
distributed. Suppression affects the mixer input only. History continues
learning in all rows.

| Evidence admitted at shifts 17/19 | Archive-equivalent bytes | Extra bytes vs all |
| --- | ---: | ---: |
| No fragment features | 17,065 | 14 |
| Only positions covered by the component dictionary | 17,061 | 10 |
| Without trust channel | 17,053 | 2 |
| Without gap positions | 17,051 | 0 |
| All fragment features | 17,051 | 0 |

The gap heuristic fired often without changing this rounded byte total.
The differences overlap. They cannot be added as independent savings.
Accounting for rounding is important when interpreting small differences.
The ablations are encoder-only measurements, outside the certificate.

### Final results

Initial development on c440967 used modes 41 and 95 as controls.
After the spatial-equivalence changes landed, the implementation was
integrated at 40debec. The final selector bypasses the mode 97–99
disagreement filters. It uses the shared column and paired table
implementation. The two builds produced byte-identical mode 101 archives.
The new evidence is placed before the eight existing symbol coordinates,
which retain their relative positions at the end of the input vector.

The same bytes as PR #119 were used (SHA-256
`0ec3a75089bb52342813496b17e51377bc9eba3cb519a444d67025354841d650`).
All profiles inferred 216 bytes per row. The final **17,043 bytes**
consist of 16,938 terminated arithmetic bytes, 17 SPB1 bytes, the 48-byte
file header and the 40-byte frame. Side information outside the archive
is zero bytes. This saves 691 vs PR #119 (mode 41), 201 vs mode 95 and **182 vs mode 98**
at 17,225 bytes, which became the incumbent during this work. It trails the [recorded PAQ8PX -8L](../evidence/experts-paq.jsonl)
by 135 bytes and -8 by 136. PAQ8PX was not timed again. The minimum
covers 22 SPB1 offers, 43 routes and the 513,305-byte literal.

With the **final** 17/20 shifts and all new features suppressed, the
encoder-only control had 16,952 body bytes, a 17,057-byte framed price.
Holding the rates fixed gives a 14-byte incremental gain for the indexed
features. Changing the rates first saved 187 of the 201 bytes. This is a
conditional breakdown for this input and order of changes.

Of 4,105,728 pixels, 979,399 had an indexed candidate and 979,303 had
nonzero fragment features. Of these, 622,919 were outside the 358,694
positions owned by the original symbol matcher. The union covers 981,613
positions (23.91% vs 8.74%). This measures opportunities to help, not
correct guesses. The early counter (143,468) requires local ink in the
current prefix or first previous row and blank second and third rows in
the window. It is a local proxy for a new stroke. Gap evidence appeared
at 261,631 positions and scaled confidence was nonzero at 978,059.
These counts overlap. In the separate narrow-mark regression, the
component matcher fired zero times and 32,122 positions received a
nonzero fragment signal.

| Held-out 4 KiB control | Mode 98 | Mode 101 | Minimum including literal |
| --- | ---: | ---: | ---: |
| Text | 160 | 164 | 160 |
| Binary | 325 | 338 | 325 |
| Mixed | 402 | 439 | 402 |
| Repetition | 116 | 117 | 116 |
| Noise | 4,228 | 4,229 | 4,185 |

All ten control packets reconstructed exactly. Noise prices are
hypothetical framed costs. Retaining the original offers matters on
these controls. There is no evidence here for replacing mode 98.

### Installed and runtime costs

The stripped combined spatial helper grew from 117,376 to 125,568 bytes.
The shared Python driver grew from 48,074 to 48,079 source bytes.
Distributing the new helper with this one archive would cost 142,611
bytes before the driver and dependencies. Adding the driver and the
1,937-byte bank_codec.py makes 192,627 bytes. Python 3.12, its standard
library, the platform loader, libc, libstdc++, libgcc_s, libm and zlib
are assumed installed. This is a General archive, not a self-extractor.
The incremental distribution cost exceeds the saving on one page.

The latest comparison ran modes 98 and 101 concurrently in separate
single-worker processes. The receipt gives per-mode wall and CPU seconds
in that order, including the independent public decode and comparison.
The harness can reproduce the pair in one two-worker run. The archived
times came from separate calls to the same single-offer routine, so their
individual totals are reported separately. The 20 historical SPB1 prices
and 43 route prices incur no new execution cost here. Reproducing the full
spatial competition also incurs the cost of running those offers. The
full General CLI additionally runs unrelated encoders, geometry detection
and strict-improvement replays. Its total time was not measured.

| Mode | Archive bytes | Encode CPU s | Decode CPU s | Encode wall s | Decode wall s | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 98 | 17,225 | 82.80 | 74.61 | 84.01 | 75.10 | 60,436 |
| 101 | 17,043 | 102.49 | 80.19 | 103.85 | 80.58 | 66,448 |

Both files recovered all 513,216 bytes exactly. The two processes used
340.54 CPU seconds including startup and exit. The additional mode costs
a full encode during selection and a replay when it improves the incumbent.
The final 98/101 controls used 65.09 CPU seconds. Building the prior
and new helpers on this host took 19.96 and 21.22 CPU seconds. The
integrated Lean run took 27.33 CPU seconds. The final isolated matcher
sanitizer took 17.24 CPU seconds to build and 0.05 CPU seconds to run.

The integrated dispatch, route, spatial and partial-shape suites passed
all 21 tests (472.47 CPU seconds). The 20 pilot encodes used 1,063.08
CPU seconds and their builds used 135.35. Across both revisions,
the tracked jobs used 4,103.04 CPU seconds in total. This includes
pilot trials, preliminary replays, comparisons, builds, repeated tests,
negative results, sanitizers and proof checks. Individual entries are
listed in the cost ledger. The final mode's encoder-only suppression
comparison used 57.03 CPU seconds before the integration, where the full
mode produced the same archive bytes. No external service was used for
encoding or decoding.

## Causal expert credit (General --spatial)

Modes 110–115 start from mode 101. When at least one local logit is
positive and one is negative, remove each of the 12 weighted contributions
in turn and recalibrate the resulting sum. These are one-step alternatives
with the same history. Restore the original calibration knots before
learning. Only the coding probability changes. Keep the mode 101 forecast
for the base model's training and history, so trace replay stays valid.

For expert j the influence is (probability without j minus baseline)/64,
truncated toward zero. The five groups each supply twelve features:

| Mode | Group | Learning rate numerator |
| --- | --- | ---: |
| 110 | Change in influence since the preceding conflict | 64 |
| 111 | Neighborhood-conditioned running cross-products of centered leave-one-out errors applied to other influences | 16 |
| 112 | Leave-one-out errors immediately left and above, zero for missing neighbors | 4 |
| 113 | Online gradient on each expert's counterfactual influence | 64 |
| 114 | Guild-style search over pairwise sums and differences, ranked by past signed correlation with coding residuals | 64 |
| 115 | All five groups, jointly trained | 16 |

All active coordinates learn clipped integer weights after the bit is
known. The correction multiplies the odds by (4096+z)/(4096-z), with z
clamped to ±3072. No noncausal selector, trained weights, hardcoded dimensions,
file identifiers or cached data enter the reader. The mode byte covers
the rate and feature choice. A newer reader is needed for these modes.

### Reproduction

Use the release build from core/build.sh. For a trusted local input set
SRC to its path and TMP to a new empty directory. The trace build is
encode-only. Its native 32-bit int layout retains unused slots for the
earlier symbol oracle. Keep traces and corpus-bearing archives local.

```sh
g++ -O3 -fopenmp -DCREDIT_TRACE core/spatial.cpp -lz -o "$TMP/trace"
CREDIT_OUTPUT="$TMP/data" "$TMP/trace" c "$SRC" 101 > "$TMP/control"
g++ -O3 research/credit_screen.cpp -o "$TMP/screen"
read stride bits < <(python3 -c 'import sys,struct; n,w=struct.unpack("<II",open(sys.argv[1],"rb").read(12)[4:]);print(8*w,8*n)' "$TMP/control")
"$TMP/screen" "$stride" "$bits" < "$TMP/data"
PYTHONPATH=research python3 -c 'from bench_experts import *
m.SPATIAL_MODES=(101,110,111,112,113,114,115)
compare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),4)' "$SRC" "$TMP/offers"
PYTHONPATH=research python3 -c 'from bench_reference import *
print(json.dumps(compare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),"-7")))' "$PAQ" "$SRC"
lean -DwarningAsError=true proofs/Spatial.lean
python3 -m unittest test_spatial test_archive_dispatch test_partial
```

The [screen](../evidence/credit-screen.txt) is mask, rate and bytes.
It replays all pixels through the arithmetic coder. Only conflict events
update the side model. Rank by bytes, then smaller rate. For the pilot a fresh trace
matched the cached mode 98 packet and all 25 prices. For mode 101 the fresh trace was cached for the grid and checked against all seven live prices.
The rate grid was screened on pic, so these are in-sample results.
Screened alternatives without integrated decoders and the hindsight
oracle are excluded from the certificate.

SpatialCredit in Lean models the five feature rules, symmetry, spatial
boundaries, gradient clipping, maximal correlation selection, neutral
odds, probability bounds and synchronized state. The measured minimum
adds six replayed offers to the earlier 66-member comparison (including
the literal). This proof is conditional on the recorded sizes. It does
not prove a global minimum, compiler correctness or the feasibility of
the oracle. The public decoder and byte comparisons check reconstruction.

### Cost and provenance

The original [mode 98 screen](../evidence/credit-screen-98.txt) used
49,705 conflicts. Its experimental build reproduced 17,220 bytes with all
five groups (5 saved), with all seven replays exact. Those local pilot
packets were never published. The integrated modes use the stronger
partial-shape baseline merged during this experiment. This changed the
conflict count to 38,106. Its trace control matched the archived mode
101 hash. Neither the pilot nor the original oracle adds a wire format.

These are separate CPU costs in seconds, including system time:

| Phase | CPU seconds | Wall seconds |
| --- | ---: | ---: |
| Cached 98 screen build and pass | 11.80 | 15.36 |
| Regenerate 98 trace, rebuild both tools and verify screen | 106.61 | 154.28 |
| Pilot release build | 18.19 | 18.51 |
| Pilot 98 plus six offers, encode and replay | 1,068.84 | 686.49 |
| Trace 101 build | 27.13 | 39.16 |
| Trace 101 generation | 85.62 | 172.95 |
| Screen 101, control and 24 trials | 5.77 | 13.05 |
| Final release build | 34.66 | 91.62 |
| Final Lean check | 27.44 | 32.41 |
| Stock PAQ8PX v218 -7 harness | 158.52 | 185.98 |

Each 4,105,728-record trace uses 558,379,008 local bytes and is never
transmitted. The original cached oracle trace predates this run. Host
setup, development retries and CI are outside these benchmark timings.
Durations overlap. Per-offer pairs are elapsed then CPU seconds. The
[stock reference](../evidence/credit-paq.jsonl) extracted the original
513,216 bytes, using 70.22 CPU seconds to encode, 88.14 to decode,
692,848 KiB peak RSS and an 818,096-byte installed executable.

### Final comparison on pic

| Mode | Archive bytes | Saved vs 101 |
| --- | ---: | ---: |
| 101 control | 17,043 | 0 |
| 110 derivative | 17,041 | 2 |
| 111 covariance | 17,043 | 0 |
| 112 spatial | 17,041 | 2 |
| 113 gradient | 17,041 | 2 |
| 114 signed expressions | 17,040 | 3 |
| 115 joint | 17,040 | 3 |
| PAQ8PX v218 -7 | 16,906 | 137 |

All seven [release packets](../evidence/credit.json) reconstructed exactly.
Mode 114 wins the tie by order. It took 73.08 CPU seconds to encode and
73.95 to decode, compared with 73.56 and 82.75 for mode 115. Both include
16,935 arithmetic bytes, 17 SPB1 bytes and 88 framing bytes, leaving a
134-byte gap. The installed helper grew from 125,568 to 141,952 bytes.
Sharing an installed reader matters here. Charging its entire increase
to this one file would cost 16,381 extra bytes net.

The seven-way run used 1,034.78 CPU seconds and 616.32 elapsed across four
workers, with peak RSS 66,660 KiB per process. The pilot tests used 555.35
CPU seconds and the final targeted regression and receipt checks 10.48.
The measurements isolate spatial candidates. Earlier offers use the linked
receipts. A complete General search includes other portfolios and extra
improvement checks, whose cost is outside these figures.

## Stroke contours and wider neural features

General's opt-in `--spatial` search retains previous SPB1 packets and
adds modes 120–124. The decoder receives the ordinary selector and
inferred width. It needs no image identifier, trained weights, dictionary
file or oracle choices. Older readers need an upgrade for the new modes.

Each nonblank step reads only the existing rolling windows of completed
pixels. At the minimum stride of 16 bits, even the 12-bit lookahead in
the previous row is behind the current bit. As in the earlier contexts,
near the margin a window can include the end or beginning of an adjacent
row. The contour bank learns after the arithmetic decision.

* Twelve contexts combine pairs of adjacent transition distances with
  the local neighborhood, left prefix or horizontal run.
* Twelve relate the nearest edge on either side to horizontal, vertical
  and previous run lengths.
* Twelve summarize overlapping 2 by 3 tiles by ink count. The rolling
  hash allows collisions. Rearranging pixels inside a tile preserves its
  count, so slightly different impressions can share evidence.
* Twelve follow six left- and right-leaning paths over eight rows.
* The full bank adds 24 contexts comparing three consecutive endpoints
  and pairs separated by a row. Each context has its own 65,536-entry
  table with two saturating counts per entry. The full bank uses
  9,437,184 count bytes. Hash collisions within a table affect prediction
  and never change how the decoder recovers the bit.

The neural model adds eight vertical columns and two offset byte windows
per row. It keeps the original 26 tables in their previous order and
appends 24 new tables, all initialized by the existing generator. Mode
120 uses a slower final mixer update. Modes 121–124 retain the partial
shape update rate. Only 123 also uses mode 114's signed credit rules.

### Reproduction

Build with `bash core/build.sh`. Set SRC to the raw corpus member,
PAQ to the stock v218 executable and OUT to a fresh output directory path.
The six-offer experiment isolates the previous winner and new candidates.
It runs the public decompressor separately on each framed archive.

```sh
PYTHONPATH=research python3 -c 'from bench_experts import *
m.SPATIAL_MODES=(114,120,121,122,123,124)
compare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), 3)' "$SRC" "$OUT"
PYTHONPATH=research python3 -c 'from bench_reference import *
print(json.dumps(compare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),"-7")))' "$PAQ" "$SRC"
PYTHONPATH=research python3 -c 'from check_symbols import controls
print(controls((114,124)))'
lean -DwarningAsError=true proofs/Spatial.lean
python3 -m unittest test_spatial test_partial test_archive_dispatch
```

The [36 exploratory encodes](../evidence/contour-pilots.json) used native
builds. Local IDs label trials only. The numbers include hypothetical
framing. These trials tested count adaptation, geometry, scan direction,
neural features and combinations. They used 2,635.77 CPU seconds for
encoding plus 175.79 for compilation, with 80,404 KiB peak encoder RSS.
Only the integrated release offers are eligible for the new certificate.
The choices were developed on pic, so the comparison is in-sample.

The Lean model covers endpoint packing, causal offsets, tile invariance,
table separation, counter bounds, column embedding range, selector and
feature counts and the measured minimum. The finite comparison appends
five offers to the previous 72, which include the literal. Previous
prices come from earlier receipts. The proof takes the prices as inputs.
The regression test links them to the benchmark and checks the old
winner's digest. Exact native reconstruction is checked by execution.

### Full pic results

| Installed reader and mode | Arithmetic bytes | Archive bytes | Difference vs PAQ8PX |
| --- | ---: | ---: | ---: |
| General 114, previous winner | 16,935 | 17,040 | +134 |
| General 120, wider network with slower mixing | 16,769 | 16,874 | −32 |
| General 121, first 48 contour contexts | 16,802 | 16,907 | +1 |
| General 122, all 72 contour contexts | 16,628 | 16,733 | −173 |
| General 123, full contours plus credit | 16,627 | 16,732 | −174 |
| General 124, full contours plus wider network | 16,499 | 16,604 | −302 |
| Stock PAQ8PX v218 -7 | — | 16,906 | 0 |

All General prices include 17 SPB1 bytes, 48 General header bytes and
40 frame bytes. The width discovery selected 216 bytes per row. Adding
the last 24 contour contexts saved 174 bytes compared with mode 121.
With these contexts, the wider network saved another 129 bytes versus
mode 122 at the same mixer update rate. The total gain over mode 114
is 436 bytes. No per-image side stream or stored model is required.

The [stock run](../evidence/contours-paq.jsonl) and [General offers](../evidence/contours.json)
use the same raw input. The winning encode and decode took 127.16
and 110.49 CPU seconds, respectively, with 79,980 KiB peak process RSS.
Stock took 113.16 and 82.46 CPU seconds, with 692,840 KiB peak. Its
harness used 196.05 CPU seconds (292.60 elapsed). An earlier reference
attempt was killed after another 21.10 CPU seconds (25.94 elapsed).

General's installed spatial executable grew from 141,952 to 146,048
bytes, versus 818,096 bytes for the installed PAQ8PX binary. Neither
is included in archive prices. Charging just the incremental 4,096 bytes
to a single file outweighs the 436-byte saving by 3,660 bytes. This is
an installed-reader comparison, not a self-extracting record. General
also uses Python and shared libraries. The release build used 25.47 CPU
seconds (32.78 elapsed). The final Lean check used 32.03 CPU seconds.

The ten [control replays](../evidence/contour-controls.json) used 63.28
CPU seconds (143.83 elapsed). Mode 124 versus 114 saved one byte on
text and repeated data, tied on binary, and lost six bytes on mixed
data and one on noise. Both noise packets lost to the literal and were
checked directly. General replaces a member only on strict improvement.

The six-offer release experiment used 1,208.60 CPU seconds (830.46
elapsed with three workers), peaking at 80,076 KiB per process. All six
decoded files matched byte for byte, and mode 114 retained its archive
hash. Targeted local checks used another 10.96 CPU seconds. Timings
overlap. Receipt timing pairs are elapsed then CPU seconds. These costs
exclude CI, setup, development retries, other General portfolios and the
additional strict-improvement replays of the full CLI. The certificate
covers the 77 recorded candidates and makes no claim beyond them.

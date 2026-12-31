# Shortest x86 program

See [stroke and trajectory predictors](contours/README.md) for full Calgary results with two word models and both loader layouts.

See the [conditional gain screen](classes/GAIN.md) for five optimizer equations and a comparison with byte-bound ordering.

See the [recursive Calgary context search](recursive_contexts/README.md) for the 63-build certificate and 572,801-byte standalone replay.

See [predictor discovery and raw x86 search](DISCOVERY_ENGINE.md) for the round 18 optimizer, machine contracts and measured limits.

See [the unified x86 optimizer](UNIFIED.md) for the round 17 search and its proof boundaries.

This standalone MinArc experiment asks how few machine-code bytes can
produce a given byte string and return within a specified work budget.
It leaves all General encoders, readers and archive prices unchanged.

The [standalone builder](standalone.py) tries both MinArc readers automatically.
The tiny64 experiment below has its own instruction grammar and prices.

## Walsh and low-rank search

The [dequant command](dequant/README.md) repacks a full Calgary checkpoint,
prices complete executables and checks the finite minimum in Lean. Its
published ledger covers 126 new files and the original 572,864-byte image.
The selected reader saves 15 bytes at unchanged main-stream size.

The [arithmetic command](dequant/stream/README.md) starts from that
572,849-byte reader and optimizes the main stream and its decoder together.
It compares 20 predictors with seven coding and implementation choices each.
The compiled winner is 572,771 bytes. See the
[byte and CPU ledger](dequant/stream/BENCHMARK.md) for the exact scope.

The [structures command](dequant/structures/README.md) takes the compact
572,716-byte control and screens five causal predictors on cached decisions.
It builds all 32 subsets with six reader configurations, including the
compact 572,615-byte checkpoint and the line-break model from the
572,220-byte checkpoint. The
[full Calgary results](dequant/structures/BENCHMARK.md) separate the
stream and decoder costs and include the finite Lean certificate.

## Calgary predictor extensions

[Round 14](APPROXIMATE.md) reuses match pointers in the main predictor
and brings in the 573,115-byte compact loader control. The combined
edit model saves 16 arithmetic bytes at a cost of 166 packed bytes.

[Round 13](KNOWLEDGE.md) records per-decision prediction gains, screens
a distilled predictor and prices all 32 subsets of the five round 12
experts. The compact control remains the minimum at 573,498 bytes.

The [round 11 transform search](TRANSFORMS.md) reached 573,566 bytes.
The [round 12 predictor screen](RELATIONS.md) tests five families inside
the main arithmetic predictor and prices two loader layouts, including
the 573,498-byte control from the reversible depth-three work. The detailed
historical results below describe the first ten rounds.

## Calgary obj2 checkpoint

The 571,670-byte resource reader remains the smallest in this branch's
four-way omission comparison. [Operand prediction](operands.md),
[shared address calculations](rebase.md) and [exact omission](omit.md)
all cost more after packaging. The winning cached reader reproduced
3,141,622 bytes. No fresh standalone replay is claimed here.
These comparisons use a fixed baseline and do not rank other branches.

## Recover redundant Macintosh resource fields in obj2

[Profiler and builder](fork_search.py) · [Encoder](fork_stream.cpp) ·
[Map](fork_fields.h) · [Jump lookup](fork_short.h) ·
[Lean](Fork.lean) · [Measurements](fork.json)

The winning 571,670-byte program saves 70 bytes relative to the width
reader. The main stream shrinks 269 bytes, the packed reader grows 199
and the other four components are unchanged. All changes apply to obj2.
This experiment targets the pinned Calgary corpus only.

| Candidate | Main | Packed reader and headers | Complete ELF |
|---|---:|---:|---:|
| Previous width reader | 497,026 | 12,928 | 571,740 |
| Map, byte assembly | 496,854 | 13,045 | 571,685 |
| Map, reversed length word | 496,854 | 13,038 | 571,678 |
| Map and jump targets | 496,757 | 13,146 | 571,689 |
| Map and shorter jump lookup | 496,757 | 13,127 | 571,670 |

Every row charges 1,102 loader bytes, 4,628 side bytes, 37,781 seismic
bytes and 18,275 picture bytes. No separate offset list ships.

* The 246,814-byte file has 96 contiguous resources in 15 types.
  Their data start at 256 and end at 245,484, where the map begins.
  Its 96 three-byte offsets can all be recovered by walking earlier
  big-endian lengths. Reference lists group DLOG and DITL separately
  while storage alternates between the two for 20 pairs.
* The 15 CODE resources cover 219,630 bytes including length fields.
  For segments 2 through 14, all 360 referenced entry points begin
  with 4E 56. The compact decoder uses segment lengths and the already
  available CODE 0 table to supply those two bytes. The first segment
  has different entry conventions. The encoder checks every implied
  bit. The reader still forecasts and learns at each skipped decision,
  advancing the interval only on transmitted decisions.
* The profiler sums ideal bit costs of the recorded forecasts. The
  7,979 aligned 4E AD patterns always have next-word residue 2 mod 8,
  but the three implied bits cost only about 37 bytes in total. The
  operands after 48 6E account for about 2,209 bytes. These are
  pattern-level measurements, not independent savings or a disassembly.

Lean checks the directory permutation, prefix arithmetic, address
alignment, label substitution, and minimum on the five measured prices.
File-specific assumptions and compiled layouts are checked empirically.
The encoder independently interval-decodes both streams. Four loader
handoffs are byte-checked. Both map-only and combined winners receive
full cached-forecast Calgary replays. There is no fresh end-to-end
execution of the standalone heavyweight predictor.

Use the same prerequisites as the typesetting experiment, with TYPESET_A
pointing to its a directory. Its forecast symlink must resolve to the
direct-stream cache containing interval.h. The winning file is written
to NEW_DIR/jump/packed3/packed.

```sh
lean -DwarningAsError=true Fork.lean
python3 fork_search.py
python3 -m unittest test_fork test_typeset test_stream_attack
python3 fork_search.py NEW_DIR TYPESET_A PATH_TO_b0 CALGARY
```


The two encoder runs, four builds with packaging, and two cached
verification builds with replay took 265.964 CPU seconds combined.
The combined candidate's verification alone used 168.804 CPU seconds
(286.010 seconds elapsed). These measurements exclude cache generation,
profiling, auxiliary checks, and standalone runtime.

## Predict line breaks by character width

[Search](typeset.py) · [Width grid](width_screen.cpp) ·
[Object contexts](obj_lanes.h) · [Mixer trials](bank_screen.cpp) ·
[Lean](Typeset.lean) · [Measurements](typeset.json)

The 571,740-byte Calgary executable saves 480 bytes against the
572,220-byte control. The ten text/code and two object files still
use the original 497,026-byte main stream. The line-break stream falls
from 5,242 to 4,628 bytes. The packed reader grows by 134 bytes to
12,928, including the width table and seismic headers. The loader,
seismic payload and picture cost 1,102, 37,781 and 18,275 bytes.

For book1, fit a regularized least squares model to character counts
before a break plus 72% of the next word's counts. Five rounds reject
outliers beyond 2.5 standard deviations. Round the widths to integers
in [1,26] and store them in the reader. Screen 189 combinations of
width quantization, word contribution, bin width and learning rate.
The winning model uses the current line width plus three quarters
of the next word's width, divided by 13. A marker, LF and a space
all terminate the lookahead. Other files retain their previous rules.
This is a corpus-specific fit. No training files or fonts ship.

| Candidate | Main | Packed reader | Complete ELF |
|---|---:|---:|---:|
| Prior reader and side stream | 497,026 | 12,794 | 572,220 |
| Widths | 497,026 | 12,928 | 571,740 |
| Widths and one object lag | 496,945 | 13,085 | 571,816 |
| Widths and four object lags | 496,903 | 13,147 | 571,836 |
| Widths and reassigned mixer row | 497,004 | 12,959 | 571,749 |

Text and object residual screens report idealized log losses in bytes.
Eleven lag combinations and eight mixer changes plus the control were
then priced with complete arithmetic coding. The two linked lag trials
passed separate interval decoding, as did every mixer trial. Replacing
one context in obj2 with a 16-bit word phase and eight earlier bits
saved 22 main bytes at a 31-byte decoder cost. The control reproduces
the original stream exactly.

Lean checks lookahead stability, index bounds, the savings and the
minimum over the five supplied prices. The linked sizes are measurements.
The winner's loader emitted the expected inner ELF byte for byte.
The full cached-forecast replay matched all 3,141,622 output bytes.
The new native predictor has not been run end to end. The replay
cost 115.877 CPU seconds, setup 6.494 and four reader builds including
packaging 52.819. Those stages exclude screening, original forecast
capture, exploratory runs and tests.

Use the same b0, Linux environment and Calgary directory as the
direct-stream experiment below, plus NumPy. PRIOR is the completed
stream_attack.py output directory. The last command creates a fresh
search and writes the winning image to NEW_DIR/a/pack/packed.

```sh
lean -DwarningAsError=true Typeset.lean
python3 typeset.py
python3 -m unittest test_typeset test_stream_attack test_shared test_adaptive
OPENBLAS_NUM_THREADS=1 python3 typeset.py NEW_DIR PRIOR PATH_TO_b0 CALGARY
```

## Direct main, object and line-break stream search

[Optimizer](stream_attack.py) · [Line contexts](line_screen.cpp) ·
[Probability calibration](stream_calibrate.cpp) · [Lean](StreamAttack.lean) ·
[Evidence](stream_attack.json)

The new 572,220-byte x86-64 candidate saves 402 bytes over 572,622.
The control's 497,026-byte main stream, 37,781 seismic bytes, 18,275
picture bytes and 1,102-byte loader stay fixed. The line-break stream
shrinks from 5,702 to 5,242. The packed reader including seismic
headers grows from 12,736 to 12,794.

The five files with wrapping use seven-bit characters and LF. The main
decoder emits a high-bit marker at each eligible space. Once the file
is expanded, the separate range decoder can see the length of the next
word without knowing which markers represent line breaks. It knows
the current column from earlier decisions. Resolving a marker leaves
the word boundary in place. The file-specific rules and context tables
are charged through the linked executable. This specialization requires
the pinned files, marker alphabet and line endings.

The line screen measured 600 parameter settings per wrapped file,
using renormalization byte counts with a fresh range per file as a
ranking proxy. The actual joint stream uses a continuous range with
one termination. Eight text/object probability calibration settings
were encoded and independently interval-decoded over all 18,022,496
decisions. The best raw main stream saved nine bytes. The linked
text adjustment costs 572,270 and the text plus object adjustment
572,296. The side-only result wins across those three and the control.
Lean proves marker separation, the local boundary property, context
bounds and the 402-byte arithmetic identity. The finite comparison
is a measured result, not a proof of global optimality.

At byte emission boundaries the control spends 446,502 bytes on the
ten text/code files, 7,304 on obj1 and 43,220 on obj2 including the
flush. This is one continuous stream. Against Parsons, text plus new
line breaks cost 7,420 extra and obj2 costs 2,777 extra. The apparent
163-byte advantage on obj1 includes different routing of 4,928 geo
bytes. These differences cannot be attributed to one algorithm.

For reproduction use the unchanged policy-zero directory b0 from
adaptive.py (image, decoder.cpp, c, learned.inc and packet.S), the same
verified signals and levels cache, and the 14-file Calgary directory.
Use the Linux x86-64 setup below with GCC 14 and Lean 4.19.

```sh
python3 stream_attack.py NEW_DIR PATH_TO_b0 CACHE CALGARY
lean -DwarningAsError=true StreamAttack.lean
python3 -m unittest test_stream_attack test_shared test_adaptive
```

The full cached replay emitted exactly the reference 3,141,622 bytes
in 285.489 CPU seconds and 490.277 wall seconds including its build.
It replaced main prediction and model updates with recorded forecasts,
checked each decoded label and file number, and decoded the side,
seismic and picture streams. The shipped loader recovered its expected
inner ELF byte for byte. The new standalone executable has not been
run end to end. Its measured stages consumed 425.202 CPU seconds,
including replay and independent text/object checks. A separate
progress-instrumented diagnostic used 113.307 CPU seconds before its
180-second timeout. Development, prior trace capture, analysis, some
preparation and test CPU are excluded.

## Can the optimizer represent Parsons at 561,481 bytes?

[Importer and optimizer](inclusion.py) · [Arithmetic repacker](inclusion_pack.cpp) ·
[Graph contracts](Inclusion.lean) · [Transport proofs](ParsonsTransport.lean) ·
[Evidence](inclusion.json)

**Linux compiler profile.** Yes, given the original five coded streams
and foreign model implementations. The importer checks the
[official transport](https://mattmahoney.net/dc/calgary_561481.zip)
against the recorded SHA-256 and validates all 14 Calgary input files.
It reconstructs the 131-byte header from the file order, lengths and
stream sizes. The resulting payload is byte-identical to the original.
The geo split moves 4,928 bytes, applying delta distances 200 and 328
with a switch at index 4,728. Its inverse is checked on the actual geo
file. Stream lengths after routing are in the evidence.

The importer retains source fragments, lifts five configuration rows
and regenerates their C++ initializer. It re-encodes all 48,036 source
bytes with the imported 325-byte ZPAQL model using libzpaq 7.15.
This produces the original compressed member, checksum included.
The model is already charged inside that member. The three packages
all extract the same d.cpp with zpaq. Prices follow the
[competition's two-file convention](https://mattmahoney.net/dc/calgary.html).

| Segment comment | a | d.zpaq | Names + fees | Total |
|---|---:|---:|---:|---:|
| Size and timestamp | 547,670 | 13,796 | 15 | 561,481 |
| Size only | 547,670 | 13,781 | 15 | 561,466 |
| Empty | 547,670 | 13,776 | 15 | 561,461 |

**Boundary of the result.** Only the comment changed. The 20-byte
saving is metadata, below the contest's improvement threshold. All
program behavior claims require deterministic extraction, compilation
and execution with the same inputs and environment as the reference.
No new full decoder replay or contest eligibility claim is made.
Source fragments retain C++ bodies. This import does not synthesize
the original neural weights, learn the five streams from raw data or
translate every operation into the native predictor grammar.
The compiler profile has no automatic promotion to standalone.

Lean covers parameterized graph composition, per-lane state isolation,
minimum-distance retrieval over past states, joint plan pricing and
conditional inclusion. The transport proofs add causal delta indexing,
byte inversion, actual member lengths, and minimality for a fixed
13,776-byte non-comment part and a variable-length comment. Python
checks concrete lengths and bytes. The generic graph and retrieval
theorems do not prove the C++ implements those abstractions.

**Native probe.** Holding a fixed, 13,811 bytes remain at 561,481.
The GCC -Oz stripped x86-64 build is 80,352 bytes. Even xz compression
of this particular binary costs 37,200 bytes, which exceeds the budget
by 23,389 before any decompressor, file interface or dependency charge.
This rules out these two representations only. The binary uses an
external input file and system libraries and is not a standalone result.

Measured CPU seconds were 13.652 for import and round trips, 11.304
for re-encoding with an already compiled helper and 78.004 for the
native build and xz probe. Excludes toolchain setup, exploratory work,
tests and Lean checks. Reproduction builds the helper inside pack_cost.
Use GNU g++ on Linux x86-64, Lean 4.19, the existing Python dependencies,
and [ZPAQ 7.15](https://mattmahoney.net/dc/zpaq715.zip) with its unmodified
libzpaq sources. Run from this directory in a fresh work directory.
The original decoder and model are not redistributed.

```sh
lean -DwarningAsError=true Inclusion.lean
lean -DwarningAsError=true ParsonsTransport.lean
python3 inclusion.py
python3 -m unittest test_inclusion test_parsons
python3 inclusion.py NEW_DIR calgary_561481.zip CALGARY /path/to/zpaq /path/to/zpaq715
```

## Sharing the mask predictor across x86 and seismic data

[Optimizer](shared.py) · [Lean](Shared.lean) · [Measurements](shared.json)

The 572,716-byte control already runs a single arithmetic coder across
24,680 normalized decoder bytes and 4,800 seismic header bytes. This
search gives the two data types different history inputs to the same
32 masks, count table, four mixer inputs and update loop. All state
is reconstructed at runtime. The winner keeps three recent bytes in
the low part of its history and fills the next five bytes from the
window starting 25 bytes back for seismic data. The first 25 positions
can read the end of the normalized decoder. The shift pair implements
this splice before the next byte is predicted.

The first 32 linked programs cross separate or tied lag banks, four
restart choices (neither table, counts, weights, both), and local
history or one to three local bytes plus lagged history. Four smaller
count tables are tried for the best combination. In the original table
size, keeping separate lag banks and carrying state into the seismic
rows gives 572,679 bytes with three local bytes. Resetting both tables
cuts the seismic contribution from 212 to 200 bytes but raises the
complete size to 572,706. Tying the lag banks with continuous state
costs 573,090. The program/seismic split uses bytes emitted before
the boundary, assigning pending interval bytes and termination to the
second part.

The compact routing family uses separate banks, continuous state and
three local bytes. It screens eight replacements per mask in descending
slot order, holding slot zero fixed. Screening ranks dictionary plus
stream length, then links the starting point and every strict improvement
and measures actual instruction widths. The five changes replace masks
in slots 31, 30, 29, 27 and 22. The search is greedy and the minimum
covers only the linked programs. The Lean checker proves the routing
identity, causal access, bank bounds and minimum on supplied costs.
It relies on the host measurements and does not verify machine code.

Every linked program was stopped at execveat and checked against the
same inner ELF. The winner was also compared byte for byte in Lean.
This carries forward [PR #59's full replay](adaptive_reference.json)
under the same launch conditions. The corpus is checked against the
14-file manifest. The experiment does not time a new full decode.
No masks, learned weights, external models or launch scripts need to
be supplied alongside the output ELF. The target is solid stdout.

For Linux x86-64 with seccomp user notification, GNU GCC, Lean 4.19
and the existing research Python dependencies, use the following
commands from this directory. The first checks the recorded ledger.
The last rebuilds from the previous executable and a Calgary directory
and writes NEW_DIR/final/winner.run and NEW_DIR/final/shared.json.

```sh
python3 shared.py
python3 -m unittest test_shared test_adaptive test_indicators test_partition test_parsons test_carry test_boot
python3 shared.py NEW_DIR MinArc-Calgary-572716.run CALGARY
```

The certified minimum across 42 linked programs is 572,622 bytes.
Loader and instructions cost 998, mask digits 104, normalized x86
12,527, seismic headers with termination 209, and unchanged streams
37,781 seismic, 497,026 main, 5,702 side and 18,275 picture.
The 248 mask proposals are screening observations only.

The completed search and validation took 651.319 CPU seconds and
633.535 summed stage wall seconds, with the screen and grid overlapping.
CPU includes grid builds and handoffs (140.697 s), mask screening
(467.419 s), finalists and Lean handoff comparison (35.094 s), and
certificate validation (8.110 s). Excludes driver startup, regression
tests, development and an aborted exploratory grid with unrecorded CPU
that attempted an oversized count table. Both the Python and host
encoder now reject unsupported sizes. Prior native replay took
1,682.341 CPU seconds separately.

## Reusing predictor state and shortening the loader

[Search](adaptive.py) · [Policies](adaptive_expert.h) · [Lean](Adaptive.lean) · [Measurements](adaptive.json)

Starting from [PR #59](https://github.com/greyphilosophy/MinArc/pull/59)
at 9537ca60251db5d4d3f278754ed19b93ee60bdaa, this uses its expert.h,
learned.inc and [replay receipt](adaptive_reference.json). Rebuilding the
control reproduces the 497,026-byte main stream and original inner ELF.
The five policies reuse existing state across 18,022,496 cached Calgary
decisions. Each stream was checked using recorded probabilities. Under
the same first-pass packing parameters, the complete control costs
572,730 bytes. Faster updates after misses save two stream bytes but
add 22 packed bytes. Forgetting, reset, variance scaling, allocation
and the joint policy cost 96, 90, 25, 23 and 166 extra bytes respectively.

Two rounds of tuning the outer coder reduced the packed decoder and
seismic header from 12,901 to 12,855 bytes. Shortening the predicate,
empty-path setup and write loop reduced the loader including masks
from 1,086 to 1,077 bytes. Caching a constant tied. Adding 37,781
geophysical, 497,026 main, 5,702 side and 18,275 picture bytes gives
572,716 bytes. Lean checks the minimum over 59 distinct measured
programs. Greedy tuning leaves untested combinations. This is a solid
stdout benchmark, with no contest archive framing.

The winning wrapper was stopped at the execution boundary and the
entire recovered ELF matched PR #59 byte for byte. Exact reconstruction
of the 3,141,622 bytes relies on that replay and equivalent execution
conditions. No fresh full replay was timed. Changed losing readers were
not run end to end. The recorded stages consumed 437.08 CPU seconds,
524.00 summed wall seconds (some overlap), excluding prior capture,
prior replay, development, separate tests and driver startup.

Run from this directory with Lean 4.19, the existing Python dependencies
and Linux x86-64 with GCC 14 and seccomp support. The first command
checks saved evidence. Reproduction also requires the PR #59 signals
and levels files in CACHE and the stream synthesis checkpoint.

```sh
python3 adaptive.py
python3 -m unittest test_adaptive test_indicators test_partition test_parsons test_carry test_boot
python3 adaptive.py --run NEW_DIR MinArc-Calgary-572771.run CALGARY CACHE MinArc-Stream-Synthesis.zip
```

## Residual indicators in the heavyweight reader

[Search](indicators.py) · [Causal layer](indicators.h) · [Lean](Indicators.lean) · [Prices](indicators.json)

These are compression experiments on forecast errors. At each main-stream
decision the existing round 10 Expert supplies a probability p. After
decoding the label y, the new layer observes e = y − p. State resets at each
file. A five-bit subset selects the following computations.

| Bit value | Correction |
|---:|---|
| 1 | Bollinger-style 32-error window. After a two-standard-deviation surprise tilt the next forecast toward 1/2. |
| 2 | MACD histogram using exponential means with periods 12, 26 and 9. |
| 4 | Centered RSI of positive and negative errors, Wilder smoothing over 14 decisions and a stabilizing denominator. |
| 8 | Scalar Kalman estimate of residual bias, with process variance 0.000001 and observation variance 0.125. |
| 16 | Kelly-style proportional allocation between the original and corrected predictions, with 1/1024 fixed sharing. On its own the alternative softens the original forecast. |

The first four signals add a bounded correction scaled by p(1-p).
The mixture settles wealth using each expert's likelihood on the decoded
bit. The alternative stays in [1/8192,8191/8192]. No external training
or serialized histories are needed.

All 32 dynamic readers are linked, stripped and measured. Each includes
one selector byte and the complete layer. The selector precedes the main
stream. The specializations remove that byte and compile only the control
or the first nonempty mask with minimum stream size. The 35th option is
the replay-backed 572,820-byte reference. It uses a different inner ELF,
so compare predictor effects against the round 10 control. The reference
has no compatible frozen forecast trace here.

The trace covers all 18,022,496 arithmetic decisions of the twelve main
files. The original geo and pic streams and the 5,702 side bytes remain
fixed. Every mask round-trips through a separate interval decoder that
updates its own predictor from recovered bits. Mask zero matches the
original arithmetic stream byte for byte. The harness also compares each
actual loader's memfd with the intended inner ELF before launch. These
checks do not establish end-to-end reconstruction for changed readers.
Only a changed portfolio winner requires a new full replay. The retained
reference is rebuilt exactly, then its observed handoff is checked against
the prior replay identity under the equivalent-launch assumption.

Lean uses exact rational indicator definitions and checks causal decoding
under a correct interval premise, warmup, conservation of shared stakes and
the finite price lists. The C++ floating-point implementation and native
execution remain empirical. The measured minimum covers these exact
programs and settings. Other gains, window sizes and predictors remain open.

Run on Linux x86-64 with the compact loader dependencies and Lean 4.19.
The first command checks sources and equations from saved receipts. The
last command uses the fusion predictions, cc580.zip, 573,614-byte round
10 ELF and the 572,820-byte reference.

```sh
python3 indicators.py
python3 -m unittest test_indicators test_partition test_parsons test_carry test_boot
python3 indicators.py --run NEW_DIR CALGARY cc580.zip ROUND10_ELF PREDICTIONS MinArc-Calgary-572820.run
```

| Variant | Main bytes | ELF bytes |
|---|---:|---:|
| Dynamic control | 497,190 | 573,492 |
| Dynamic Bollinger or Bollinger with Kelly | 497,183 | 573,484 |
| Dynamic all five | 497,200 | 573,501 |
| Compiled control | 497,190 | 572,953 |
| Compiled Bollinger | 497,183 | 573,178 |
| Retained prior reference | 497,061 | 572,820 |

Each linked trial charges 1,091 loader bytes including masks plus the
packed program and geo header, 37,783 remaining geo bytes, the selector
if present, main, 5,702 side bytes and 18,275 picture bytes. Compiling
only the Bollinger layer increases the packed prefix from 12,912 to
13,144 bytes. The reference instead charges 1,086 loader, 12,915 prefix,
37,781 remaining geo, 497,061 main, 5,702 side and 18,275 picture.

New work used 385.164 CPU seconds. Screening and independent arithmetic
decoding used 211.471, initial reader preparation 9.906, linking, packing
and observing the 32 dynamic readers 112.610, two specializations 32.551,
reference verification 2.021 and final validation 16.605. Summed stage
wall time was 516.376 seconds with overlap. The retained reference's
prior inner replay used 3,442.077 CPU seconds. Cached teacher capture
and forecast preparation used 1,721.868 and 456.666 CPU seconds in the
earlier fusion experiment. Historical costs are separate. Timings exclude
development, unit tests, interpreter startup and CLI file staging. No
full decoding time is inferred from the forecast trace.

## Cross-file partition portfolio

[Optimizer](partition.py) · [Direct reader](partition.cpp) · [Prefix search](partition_boot.py) · [Lean](Partition.lean) · [Evidence](partition.json)

**572,820 bytes** is the least price in this 189-entry menu. It improves
the dequantization reference by 29 bytes. The executable emits the
3,141,622 Calgary bytes in alphabetical file order on Linux x86-64.
A stdout program has a different contract from writing fourteen files.

| Stage | Choices | Best complete ELF | Verification |
|---|---:|---:|---|
| Direct partition reader | 84 | 1,097,728 | Both reader winners executed and compared |
| Round 10 prefix | 81 | 573,084 | Same inner ELF as the verified replay |
| Dequantization prefix | 24 | 572,820 | Same inner ELF as the verified replay |

The winner keeps the existing 1,086-byte loader including its 100-byte
mask description. Its predictor uses prior 0.014, smoothing 0.1 and rate
1e-10. The 12,915-byte packed prefix covers the normalized program and
4,800 seismic header bytes. The remaining streams cost 497,061 main,
37,781 seismic, 5,702 side and 18,275 picture bytes. No weights, plans,
digests or competition metadata are required beyond the executable.
The search report and proofs are host tools and do not ship.

### What the five additions did

1. Rank 13 candidate strides by equal byte pairs in geo. Search widths
   1 and half the stride for the best two, plus the original layout
   and the split observed in Parsons' decoder.
2. Use stable two-way extraction and scatter, optionally coding a
   modular difference against a prior extracted byte.
3. Jointly price each cut with 8-bit or 16-bit byte history and both
   page readers. All direct prices include 8 recipe bytes and three
   24-bit stream lengths. Fixed components are measured once per reader.
4. Either continue obj1's adaptive state into the extracted lane or
   reset at the file boundary. For the winning cut, sharing cost 1,179
   bytes. The winning split takes the first two of each four geo bytes,
   differences at lag two and resets. It saves 5,014 bytes in this
   simple reader compared with its best unsplit variant.
5. Charge the actual linked reader. The bounded 8-row, 256-neighbor
   vote from [PR 56](https://github.com/greyphilosophy/MinArc/pull/56)
   uses a static ring here. It reduces pic from 20,359 to 19,673 bytes
   and increases reader cost from 3,035 to 3,698. Net saving is 23 bytes.
   The stronger dequantization decoder already stores pic in 18,275
   bytes. The direct reader's gains cannot be added to the prefix gains.

The direct track uses the existing lightweight SFX byte model for the
other files. It is an independent comparison. Reordering a file inside
the heavy predictor invalidates the earlier replay. The prefix tracks
vary only the loader, including three header traversal orders on round
10. All 105 freshly linked programs were stopped at execveat and their
inner bytes compared. The dequantization control was rebuilt exactly
from the pinned reference. [Prior execution record](partition_reference.json)
and [round 10 control](boot.json) are trusted premises. Full output
correctness for a repack assumes a successful equivalent launch. There
was no fresh end-to-end execution of the winning repack. The measured
minimum is a byte-price result, independent of that assumption.

Lean checks stable inversion, cross-file recovery, general causal
delta inversion, state continuity, joint minimization and machinery
costs. The checker regenerates the measured lists and proves membership
and lower bounds. These proofs rely on measurement and do not formalize
native execution or establish a minimum outside the listed menu.

### Reproduce

Use the compact loader dependencies, GCC 14.2, POPCNT, Lean 4.19 and
Linux x86-64 with seccomp user notifications and procfs. Supply the
round 10 inner ELF with SHA-256 beginning e10c33b0 and the 572,849-byte
dequantization executable matching partition_reference.json. Supplied
executables are data. The linked programs use local source files.

```sh
python3 partition.py
python3 -m unittest test_partition test_parsons test_boot test_carry
python3 partition.py --run NEW_DIR CALGARY ROUND10_INNER MinArc-Calgary-572849.run
```

The recorded stages consumed 292.682 CPU seconds and 368.880 summed
wall seconds. Stages overlapped. Direct search and both full replays used
41.310 CPU seconds, round 10 used 159.623, dequantization used 80.799
and final accounting with Lean used 10.950. The two direct decoders
used 5.631 and 9.670 CPU seconds respectively. The historical
dequantization replay consumed 3,442.077 CPU seconds, excluded from new
costs along with previous training, development, tests, downloads and
CLI staging. No fresh winning decoder time is claimed. Per-stage peak
process RSS is a high-water mark, not aggregate memory.

## Parsons predictor search

[Optimizer](parsons.py) · [Models](parsons.h) · [Lean](Parsons.lean) ·
[Measured prices and handoff receipts](parsons.json)

The [contest archive](https://mattmahoney.net/dc/calgary_561481.zip)
is a 561,973-byte transport ZIP. Its two entries cost 547,670 bytes for
`a`, 13,796 for `d.zpaq`, and 15 in filename and per-file charges under
the [rules](https://mattmahoney.net/dc/calgary.html). The expanded C++
is 48,036 bytes. Model constants embedded in that code are included in
the compressed source charge. We unpacked and inspected the pinned source
without executing the entrant's program.

| Contents of a | Bytes |
|---|---:|
| 14 file descriptors and 4 stream sizes | 131 |
| Ten text and code files | 444,324 |
| obj1 plus selected geo bytes | 7,467 |
| obj2 | 40,443 |
| Remaining geo | 37,361 |
| pic | 17,944 |

The source routes 4,928 geo bytes to the obj1 stream. It also uses two
delta strides on that part. Treat the stream assignments as a joint
representation. The 568,668-byte experimental repack has 555,044 bytes
of streams and 13,624 bytes of packaging. Against Parsons this is
7,374 more data bytes and 187 fewer packaging bytes. This accounting
does not assign those bytes to individual algorithms.

### Search and evidence

The 573,115-byte MinArc control has an independent [replay](boot.json)
for all 3,141,622 bytes in alphabetical concatenation. This research track
emits stdout. Competition scores require all fourteen files. The repack
of Szewczyk uses a different decoder and remains conditional.

Each bit enables one causal component in the existing round 10 reader.
These small experiments are inspired by the public description. They do
not implement the entrant's exact models.

| Bit value | Candidate |
|---:|---|
| 1 | Single hard-gated LSTM cell with bounded local online updates |
| 2 | Tagged 32-bit history cache of residuals and cell or teacher features |
| 4 | Binary PPM with 16-bit, 8-bit and uniform backoff |
| 8 | Adaptive residual mixer in place of fixed feature coefficients |
| 16 | File-specific bit-position counts |

Only the teacher forecast and file number enter prediction. The model
updates after observing a bit. Every mask re-encodes all 18,022,496
main decisions and an independent interval reader checks the decisions
using recorded probabilities. The rest of the packet stays fixed. A
separate small test regenerates predictions from decoded bits. Sampling
the most promising masks by stream length can miss a cheaper decoder.

The finalist set contains the control, cache, cell plus cache, PPM plus
mixer, cache plus PPM plus mixer, all five and the first stream winner.
Duplicates count once. Each gets an actual compact ELF and a two-file
compiler package. The latter includes preprocessed source, build commands,
assembly and linker script in d.tar.xz plus payload and 23 bytes of file
charges. It keeps 4,800 geo bytes in the data file that the ELF packs with
its prefix. The compiler and system utilities are assumed available.
Extraction and compilation are measured and the loadable image is compared
byte for byte after removing the section table. The local research format
does not establish submission eligibility.

Lean proves causal synchronization under an interval premise, cache
and range properties, the gap arithmetic and least **measured** prices.
It does not verify C++ floating point or the x86 implementation. The actual
loader handoff is checked with Carry.lean. Only the control inherits the
pinned replay. Changed inner programs remain conditional. Neither the
cached teacher nor the receipts ship. No new decoder replay time is
inferred from a screen or a handoff.

### Reproduction

Use GCC 14.2, Lean 4.19, Linux x86-64 with seccomp notifications, zpaq 7.15
and the dependencies of the fusion and compact loader experiments.

```sh
python3 parsons.py
python3 -m unittest test_parsons test_boot test_carry
python3 parsons.py --run NEW_DIR CALGARY cc580.zip ROUND10_ELF PREDICTIONS calgary_561481.zip /path/to/zpaq
```

Use the original 573,614-byte round 10 ELF. PREDICTIONS is the pinned
`trial/predictions` from fusion.py. To regenerate it, run fusion.capture,
then fusion.setup on the trial directory and fusion.recode with the returned
key and mask 0. The prior teacher capture and forecast preparation took
1,721.868 and 456.666 CPU seconds, respectively, already recorded in
fusion.json. The prior standalone replay took 1,047.570 CPU seconds.
The new report sums archive audit, screen (including compilation), builds,
compiler round trips, handoffs and final Lean validation. Stage wall times
overlap. Costs exclude downloads, interpreter startup, CLI orchestration,
development tests and prior runs. Peak process RSS is a high-water mark,
not an incremental memory cost.

| Mask | Main stream | Standalone ELF | Compiler package |
|---:|---:|---:|---:|
| 0 | 497,190 | 573,115 | 580,253 |
| 2 | 497,181 | 573,353 | 580,968 |
| 3 | 497,179 | 573,673 | 580,966 |
| 12 | 497,106 | 573,353 | 580,889 |
| 14 | 497,078 | 573,399 | 580,865 |
| 31 | 497,080 | 573,748 | 580,867 |

The 32 screens took 341.371 CPU seconds. The full measured workflow took
537.723 CPU seconds. Mask 14 saved 112 stream bytes and added 396 packed
bytes. The control remains the cheapest finalist in each format.

## Proof-carrying loader transformations

[Carry.lean](Carry.lean) separates five obligations.

1. Check every byte of the recovered ELF against a pinned reference. On Linux
   x86-64, [handoff.c](handoff.c) stops a freshly rebuilt, byte-identical
   wrapper at execveat and reads the actual memfd before denying execution.
2. Require independent reconstruction evidence for that inner program,
   target, output interface and execution context.
3. Compose the two facts assuming successful, equivalent launch. The Lean
   theorem is conditional on that premise. The observer, Linux, toolchain,
   SHA-256 bindings and prior measurements remain trusted.
4. Reuse a receipt only with a separately trusted pin and matching bindings,
   including verifier sources. An untrusted cache alone grants nothing.
5. Recheck changed packaging. Fall back to replay for an unproven native
   candidate or reject changed references. Keep the external files case
   conditional until a complete independent replay is available.

Run from this directory with the compact loader dependencies, GCC, Linux
seccomp user notification, procfs and Lean 4.19. The two input paths denote
the 568,668-byte wrapper and Szewczyk's December 19 original, respectively.
Use a private scratch cache for a fresh check. For reuse, authenticate the
commit containing this pin independently of the cache.

```sh
python3 carry.py "$(mktemp -d)" /path/to/packed /path/to/restore
python3 carry.py carry_cache /path/to/packed /path/to/restore --pin 3dd2efaeb79a7b1791e5826bf4368d82a585733f7e19043b28102c20a85e1914
python3 -m unittest test_carry test_boot
```

For native optimization add `--carry CACHE` and optionally `--pin SHA256`
to `boot.py --run NEW_DIR REFERENCE CALGARY`. The unchanged native inner
ELF can inherit the round 10 stdout replay under equivalent launch.
A carried result writes carried.json. Default runs still replay.
The stdout receipt cannot establish correctness of the 14-file decoder.

[Measurements](carry_results.json) include a separate native control.
The external ELF charges 1,195 loader bytes including masks, 12,429
compressed prefix bytes and 555,044 unchanged bytes. It recovered all
578,044 bytes at handoff. The 1,038-byte host receipt brings combined
storage to 569,706 bytes if bundled, excluding verification tooling and
reference files. Neither checker nor receipt runs or ships in the ELF.

| External operation | Wall seconds | CPU seconds |
|---|---:|---:|
| Original build, separate run | 6.764653 | 6.505441 |
| Fresh verification including rebuild | 23.116002 | 10.823870 |
| Pinned reuse | 0.032486 | 0.017810 |

Verification timings cover the Python operation and waited children,
excluding interpreter startup. The fresh run includes 4.178353 CPU seconds
to rebuild, 2.232968 to observe and 4.376915 for Lean. The balance covers
input, binding, cache and other overhead. These are single-run observations.
An earlier replay produced only six matching files (1,383,336 bytes) in
8,439.364 wall seconds. Its sandbox did not record the decoder's CPU time.
Full reconstruction, total decoder costs and a new minimum remain open.

## Compact prefix loader

**573,115 bytes** is the smallest verified executable here. It saves 383
bytes against the 573,498-byte depth-three reference and 499 against round
10. The reference SHA-256 is
`a4190bb874ee30d3dea15e45913ae72f226a5773058a73b960b9c0aeaa3b4e28`.
Its 588,494-byte inner program is identical to the round 10 inner ELF.

The [SSE2 reader](compact.S) reconstructs 32 masks from delimited integer
digits, preserves the scalar order of the four weight-bank sums and
updates four independent weights together. Its code, constants and ELF
headers take 1,117 bytes. The fixed-layout control with 139 mask bytes
and a 12,968-byte packed prefix cost 573,174 bytes.

[The screen](boot.py) visits mask slots 31 through 1, testing replacements
by 0, then 65535, then 16777215 in three passes. It keeps a substitution
only if the packed bytes plus all mask digits shrink. Slot zero stays
fixed. This greedy path measured 94 rows including its control. The best
row (44, one-based) used 105 mask bytes and 12,943 prefix bytes. These
include the packed decoder and seismic header information. The 558,950
unchanged bytes comprise main 497,190, side 5,702, geo 37,783 and pic
18,275. No selection tag or external model is required.

[Lean](Boot.lean) checks the minimum over the previous 573,498-byte price
and the [recorded path](boot.json). The Python checker reconstructs the
sequence of proposed masks. Costs assume the fixed loader layout. Only
the selected new layout needs a complete replay to witness the minimum.
Native arithmetic, the assembler and the measured prices are empirical
inputs. This does not exhaust other mask combinations, predictors or x86.

The winner recovered the pinned inner ELF exactly in a check build.
The actual executable independently reproduced the 3,141,622-byte
manifest concatenation from an empty directory with an empty environment.
The single-thread run used GCC 14.2, GNU ld 2.44 and Lean 4.19 on x86-64
Linux (POPCNT required by the inner reader). The benchmark used 1,141.088
CPU seconds including reference recovery 1.563, search 86.843, winner
build 2.645, replay 1,047.570 and certificate 2.466. Replay took 1,049.948
wall seconds with a process peak of 757,656 KiB. Development, independent
tests and historical reference costs are excluded.

```sh
python3 boot.py
python3 -m unittest test_boot
python3 boot.py --run /tmp/new-boot reference.run /path/to/calgary
```

The third command requires a new directory and the pinned depth-three
reference as data. It produces candidate.run and boot.json. Never run
arbitrary supplied executables.

### Separate storage comparison

[boot_price.py](boot_price.py) accepts the extracted, digest-pinned
December 19 and December 22 Szewczyk ELFs from the
[Calgary list](https://mattmahoney.net/dc/calgary.html) in that order.
The two external ZPAQ packages are 567,847 and 548,447 bytes. Their ELFs
contain 23,000 and 35,776 prefix bytes respectively. The actual streams
start after four little-endian 24-bit lengths at the end of each prefix.
The [storage experiment](boot_prices.json) leaves these streams intact
and repacks the prefixes without another call filter. The 1,195-byte
loader brings the totals to 568,668 and 550,751 bytes. Verification
recovered the supplied ELFs byte for byte. Neither external decoder was
executed. These prices are excluded from the native Calgary certificate.
The comparison used 4.416 additional CPU seconds.

## Integrated Calgary recipes

[The integrated search](fusion.py) runs inside the Round 10 x86-64 reader.
It retains the teacher, 18-bank residual mixer, PPM, numeric stream,
Hamming patch model, prefix packer and winning layout flags. The old
program is the control. The [nine measured programs](fusion.json) cover
the explicit ablations below. Other mask combinations remain open.

| Main mask | Page variant | Main | Page | Packed prefix | Complete ELF |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 497,190 | 18,275 | 12,968 | **573,614** |
| 0 | 1 | 497,190 | 18,276 | 12,981 | 573,628 |
| 1 | 0 | 497,181 | 18,275 | 13,305 | 573,942 |
| 18 | 0 | 497,124 | 18,275 | 13,415 | 573,995 |
| 20 | 0 | 497,166 | 18,275 | 13,447 | 574,069 |
| 22 | 0 | 497,104 | 18,275 | 13,485 | 574,045 |
| 30 | 0 | 497,153 | 18,275 | 13,503 | 574,112 |
| 31 | 0 | 497,144 | 18,275 | 13,602 | 574,202 |
| 31 | 1 | 497,144 | 18,276 | 13,608 | 574,209 |

Every total includes the other 37,783 geo bytes, 5,702 side bytes and
1,696 bootstrap bytes. The packed prefix includes the 4,800 raw seismic
header bytes. All model choices are compiled into the priced binary.
The trace and forecast cache are host-only. No external inputs are needed
by the emitted ELF.

[Shared predictor code](fusion.h) uses these mask values.

* 1 regenerates 20 bits for each of 241 news markers and 128 bits from
  the repeated obj2 resource header. The dictionary escape distinguishes
  two shell lines. Remaining decimal digits are still coded. Both models
  learn the implied bits, while the arithmetic interval is left alone.
  The host rejects a wrong implication or count. This saves nine main
  bytes alone, despite removing 4,948 arithmetic decisions.
* 2 adds hashed word-prefix and previous-word bit counts over the
  teacher's transformed text. 4 adds lane and stride contexts for the
  two object files. The prediction path switches at file boundaries.
* 16 adds per-file, per-bit mixer rows alongside the shared correction
  on the existing Expert forecast. 8 adds a per-weight cumulative
  squared-gradient term to the learning rule. Comparing 22 with 30,
  this update increased the stream by 49 bytes.
* Page variant 1 replaces one distant-row context with a local combination
  of the left and previous-row strips. It retains the existing patch votes.

The [Lean model](Fusion.lean) proves reconstruction and final state equality
for a conforming omission trace, normalized interval bypass, causal header
access, context bounds and a minimum over the measured menu. Extending an
earlier lower bound requires its original assumptions. The proof takes
native prices as inputs. It does not certify compiler semantics or global
optimality. Every recoded stream is checked with an independent interval
decoder. The winning and fully enabled ELFs each reproduced all 3,141,622
bytes of the manifest concatenation exactly.

| Phase | CPU seconds |
|---|---:|
| Source capture and verification | 1,721.868 |
| Page encode and decode | 504.144 |
| Search including control, build and packing | 836.590 |
| Winning ELF replay | 3,518.146 |
| Fully enabled ELF replay | 3,166.156 |
| Lean certificate | 8.387 |
| **Measured benchmark total** | **9,755.291** |

Phases overlapped on a loaded host. Timings are individual observations.
The total sums top-level CPU costs once, including child processes. It
excludes development, tests and an abandoned attempt to capture the trace
from an instrumented incumbent that reached 1,200 seconds of wall time.
Its CPU cost was not recorded. The completed capture uses the pinned
cc580 source and matches the exact Round 10 signal digest.

Run the saved certificate or rebuild in a new directory using the same
GCC 14.2.0, binutils 2.44, Lean 4.19.0 and pyppmd environment as Round 10.

```sh
python3 fusion.py
python3 -m unittest test_fusion test_recipes
python3 fusion.py --run /tmp/fusion-work /path/to/calgary /path/to/cc580.zip /path/to/round10.run
```

The work directory retains fusion.json and trial/elf0 through trial/elf8.
Use the receipt's zero-based index to locate the winner.

## Independent semantic recipes

[recipes.py](recipes.py) adds a second search that can change the bytes fed
to the predictor. It uses a separate, simpler model than round 10. The
**573,614-byte incumbent won this comparison**. To check the saved measurements,
run the first command. The second rebuilds and replays the experimental
ELF. Add `--incumbent PATH` to emit the smaller of the new ELF and the
digest-pinned round 10 program. The output and its adjacent .json receipt
must be new paths.

```sh
python3 recipes.py
python3 recipes.py /path/to/calgary /tmp/recipes.run
python3 -m unittest test_recipes
```

The pinned manifest supplies 14 independent frames. The one-byte recipe
selects transforms and model components. A three-byte little-endian length
counts transformed bytes. Four bytes terminate each range stream. The
decoder consumes the next frame immediately after the last renormalization.
The reader contains all branches, so its size is fixed across choices.

* Bits 0–1 select identity, NUL-delimited article bodies with canonical
  decimal length recovery, or two- or four-byte lane transposition. Partial
  final rows stay in place. Bit 7 removes duplicate resource metadata
  before transposition. The encoder requires identical headers and
  consistent lengths. It stores the resource map offset.
* Bits 2–3 select base byte contexts or add stride 2, 4 or 216 contexts.
  The page uses causal pixel neighborhoods on the 216-byte rows.
* Bit 4 adds hashed conditional bit counts keyed by the evolving lowercase
  word prefix, optionally paired with the previous word. This models
  continuations without enumerating a full vocabulary.
* Bit 5 adds per-weight accumulated squared gradients and a bucketed
  inverse-root rate to a fixed update. Bit 6 enables a local second mixer
  keyed by the previous byte class and bit position. Both learn after
  decoding the current bit. Counters use frame epochs and weights reset.
  See [recipes.cpp](recipes.cpp) for the shared encoder and reader.

### Calgary measurements

The [receipt](recipes.json) covers 228 frame encodes. Independent resets
make these sufficient to price all 1,068,725,302,198,272 combinations
of the specified menus. The reader occupies 2,424 bytes, including ELF
headers. Frame headers cost 56 bytes. Coded streams including termination
cost 878,949 bytes. The 881,429-byte ELF reproduced all 3,141,622 bytes.
With all recipe bits clear the same reader would cost 1,020,449 bytes
including its frames. CPU time was 267.35 s for compilation and search,
26.70 s for ELF replay and 5.37 s for the Lean receipt check. Timings are
single observations on this host. No external decoder or dictionary is used.

Holding every other selected bit fixed gives the following frame savings.
Do not add the rows together because the features interact.

| Enabled feature | Bytes saved |
|---|---:|
| Second mixer across 14 files | 67,928 |
| Spatial contexts on pic | 46,117 |
| Word contexts across 10 text and source files | 18,115 |
| Adaptive rates where selected | 11,706 |
| Four-byte stride contexts on obj2 | 9,169 |
| Article regeneration on news | 767 |

Removing 28 raw resource header bytes increased the obj2 frame by four
bytes at its winning predictor settings. The search rejected that transform.

[Recipes.lean](Recipes.lean) checks abstract reconstruction properties,
causal indexing, rate damping, mixer bounds, interval splitting and the
minimum over independent menus plus the incumbent. The checker validates
the recipe IDs and instantiates the proof with the measured costs. Native
code correctness, the measured costs and completeness beyond these menus
are outside this proof. Byte equality is tested by executing the generated
reader. The search does not combine these predictors with the incumbent's
shared arithmetic state.

## Sequential Calgary search

Through round 10 the minimum was **573,614 bytes** over the previous discovery
family and 414 additional measured rows, including one repeated control
in each of 10 rounds. Each round first reproduces the incumbent ELF by digest.
A new minimum must pass Lean and a fresh byte comparison of the selected
standalone executable against all 14 manifest files before the next expansion.
The contract is Linux x86-64, empty environment, no input files, sorted
concatenation on stdout. The selected patch matcher requires POPCNT.

| Round | Rows | Whole ELF | Saved | Search CPU s | Proof CPU s | Replay CPU s | Total CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1. Tail calibration | 41 | 578,011 | 4 | 161.37 | 32.24 | 291.47 | 485.08 |
| 2. Residual mixer | 41 | 576,325 | 1,686 | 203.14 | 35.77 | 308.43 | 547.34 |
| 3. Scan and neighborhood | 36 | 575,736 | 589 | 156.07 | 22.27 | 237.40 | 415.73 |
| 4. Patch matching | 13 | 574,914 | 822 | 310.61 | 23.35 | 276.51 | 610.47 |
| 5. Conditional mixer | 41 | 574,488 | 426 | 395.68 | 46.12 | 333.39 | 775.19 |
| 6. Seismic distribution | 61 | 574,207 | 281 | 201.23 | 37.44 | 279.39 | 518.06 |
| 7. Byte PPM | 25 | 574,035 | 172 | 892.14 | 36.51 | 363.33 | 1,291.98 |
| 8. Reader packing | 97 | 574,034 | 1 | 159.68 | 40.84 | 338.43 | 538.95 |
| 9. Gradient conditioning | 34 | 574,034 | 0 | 451.45 | 39.47 | 340.42 | 831.35 |
| 10. Compiler layout | 25 | 573,614 | 420 | 56.96 | 43.22 | 377.69 | 477.87 |
| Sum | 414 | | 4,401 | 2,988.33 | 357.23 | 3,146.45 | 6,492.01 |

Measured on a Xeon Platinum 8573C with GCC 14.2 and Lean 4.19.0. Search
includes preparation, recoding, compilation, all losing trials,
stream checks and bootstrap reconstruction. Timings include process and
child user and system CPU. Totals use unrounded values. Cold setup adds
518.638 CPU s for the original 2010 trace and 283.380 CPU s for the
instrumented forecast capture ([signals.json](signals.json)). The combined
cost is **7,294.03 CPU s**. The pinned previous search is an
input. Its historical CPU is in [discovery.json](discovery.json). We also
spent 35.272 CPU s rechecking that baseline before starting. Research,
independent tests and development retries are outside benchmark CPU. An
aborted seismic pilot lasted about 100 wall seconds before the fix below.
The high-water RSS field is cumulative for each measuring process and its
largest child, so it can include earlier work such as Lean.

| Final physical component | Bytes |
|---|---:|
| Main arithmetic stream | 497,190 |
| Side information | 5,702 |
| Seismic samples | 37,783 |
| Image | 18,275 |
| Compressed decoder and seismic header bytes | 12,968 |
| Loader including ELF overhead | 1,696 |
| **Complete executable** | **573,614** |

The 4,800 uncompressed seismic header bytes are inside the packed prefix.
All schedules, weights at initialization, model code and constants needed
at replay are charged in the file. Tables learned during decoding start
from the reader's initialization. No reference trace, search receipts or
champion program are read at replay.

- ELF SHA-256 `7a85d23955b53241a4e1664aedf87006747628dff4a74bdb3af26eb7cb1f898e`
- Output SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`
- Output 3,141,622 bytes, 378.135 wall seconds

An additional clean build reproduced the exact bytes in 9.001 CPU s.
A second execution with stdin closed to data verified the manifest offsets,
individual SHA-256 digests, exact bytes and absence of a trailing suffix
in 379.655 CPU s. See [frontier_members.json](frontier_members.json).
These two replays ran concurrently, so their CPU is useful for budgeting
but the wall times are not isolated speed benchmarks. A separate round 9
check compared cached and uncached recoding of configuration [1,1,13].
Both emitted 497,198 identical bytes. Their CPU times were 7.475 and
39.656 s respectively. All three extra checks are outside the search table.

### Optional ZIP delivery

This is a separate measurement with an external ZIP reader. With zlib
1.4, storing the 573,614-byte ELF and trying DEFLATE levels 1 through 9
gave a minimum package of 573,512 bytes. The best body uses 573,400
bytes plus 112 ZIP bytes for the single file named restore. Four levels
tie. All ten packages unpacked to the same verified ELF. Pricing and
round trips used 0.168 additional CPU seconds, excluding Lean. Different
zlib builds can choose other encodings. The raw minimum is unchanged.

```sh
python3 envelope.py
python3 envelope.py --image restore10 --output calgary.zip > zip-run.json
```

The first command checks the [recorded prices](envelope.json) in Lean.
The second rebuilds from the pinned ELF, checks and saves the shortest
ZIP. This delivery excludes the external unpacker's size and runtime.

### What the comparisons mean

The [Calgary archive list](https://mattmahoney.net/dc/calgary.html)
reports package sizes. [rivals.json](rivals.json) records actual ELF sizes
and hashes after extraction. Only lengths and physical byte matches are
compared. The external programs were not revalidated against our stdout
contract. This is not an official contest entry.

| Entry | Archive | Extracted ELF | Identical stored suffix |
|---|---:|---:|---:|
| Mills | 574,266 | 574,462 | ZIP |
| Szewczyk | 570,421 | 582,643 | 555,799 |
| Szewczyk | 567,847 | 578,044 | 555,056 |
| Szewczyk | 548,447 | 568,882 | 533,119 |
| Immediata | 544,546 | 566,754 | 527,562 |
| Szewczyk | 540,067 | 561,105 | 524,546 |

For each ZPAQ file we measured the longest identical suffix just before
the six-byte trailer. The boundary does not establish the semantics of
every byte. The 561,481-byte Parsons ZIP contains 547,670 bytes of data,
13,796 of packaged source and 15 of ZIP overhead. It has no comparable
standalone ELF. Recompute the table with `python3 rivals.py DIRECTORY`
using NUMBER.zpaq (574266.zip for Mills), with each original extracted
member under NUMBER/. The script reads these files without executing them.

Round 6 first passed Mills. Relative to the Mills physical split, the
main and side streams saved 1,426 bytes and the picture saved 851. The
seismic samples cost 277 more and the reader cost 1,745 more. The net
was 255 bytes. The latest ELF beats Mills by 848 bytes. Reaching
568,882 now requires 4,732 further bytes. External archive framing
can reverse the ranking, as proved for two entries in [Comparison.lean](Comparison.lean).

The split explains why the next target is hard. The 548,447-byte
archive's extracted ELF has a 533,119-byte common suffix and 35,763
remaining bytes. MinArc has a 558,950-byte fixed tail and 14,664 bytes
outside it. The 21,099-byte saving outside that suffix only partly
offsets the 25,831-byte longer tail. This physical comparison does not
assign the difference to one predictor.

Lean checks that all 25 compiler options have the same 558,950-byte
stream total and at least 14,664 bytes of packed reader and bootstrap.
To beat 568,882 by reader improvements alone, at most 9,931 bytes
are available. To match a 511,909-byte budget, stream savings must be
at least 47,041 bytes plus every byte of reader overhead. That last
bound applies to a hypothetical equal byte budget. The 511,909 archive
and our ELF have different delivery rules.

### Mechanisms and checks

1. Calibrate the smaller tail probability. Also test histories of recent
   prediction errors. The original predictor keeps its own state.
2. Record five intermediate probabilities, eight component forecasts,
   file and context information and the original probability for
   18,022,496 decisions. Verify the reference decisions and strip every
   target bit before forecasting. Learn residual log odds online.
3. Reverse the vertical or horizontal scan and search bit neighborhoods
   and update rates. Restore orientation before emitting the page.
4. Following the patch-matching direction described in Andrew Epstein's
   Calgary entry, compare causal strips in a linked index, vote by Hamming
   distance and add nearest-class distance as a second mixer feature.
5. Specialize the correction by partial byte, file, disagreement, confidence
   and failure history. All weights are updated after recovering the bit.
6. Tune the initial covariance, scale, memory and clipping of the numerical
   predictor. One pilot reached a zero frequency at sample index 11,591.
   The new variants evaluate the smaller tail in factored form to avoid
   cancellation. Round6 proves the rational identity. The old control
   retains its original arithmetic.
7. Inspired by Szewczyk's targeted PPM and the PPM component of Parsons's
   entry, track transformed byte suffixes in a trie. Exclude known symbols,
   distribute escape mass, and test count-update exclusion. Convert the
   resulting byte distribution into eight sequential binary probabilities.
8. Price different numbers of prefix masks, initial weights, smoothing
   and update rates. Each bootstrap must regenerate the full inner ELF.
9. Scale learning by an estimate of logistic curvature and discount shared
   banks. The host can cache the PPM levels from the control. The deployed
   decoder recomputes them online.
10. Recompile the fixed-packet winner with a bounded list of GCC options.
    Keep the entire packet digest fixed and compare the wrapped programs.
    Disabling the second instruction scheduling pass with
    `-fno-schedule-insns2` saved 420 packed bytes.

### Certificate boundary and reproduction

[Grid.lean](Grid.lean) independently enumerates the ordered choices.
[frontier.py](frontier.py) generates the measured Lean rows from each
receipt. [Frontier.lean](Frontier.lean) checks coverage, component totals,
the control and the minimum, then takes the union with the preceding
family. For every strict improvement the checker also proves that the new
length was absent from the previous priced family. Each round fixes the
previously selected settings it does not vary. This covers the union
of those finite tables, with no extrapolation to their Cartesian product
or all x86-64 programs. The model lemmas cover mathematical invariants.
The correspondence of compiled code, measured sizes, floating-point
behavior and output bytes is tested empirically. Only selected programs
receive full standalone replay. Offline checking does not execute an ELF.

Run in isolation with the pinned archive, pyppmd and compiler from the
discovery experiment. The check command needs only the repository, Python
and Lean. Each benchmark uses prior checked-in receipts. Omit the optional
trace and signals arguments to regenerate both from the pinned reference.

```sh
python3 frontier_cli.py check 10
python3 -m unittest -v test_frontier
python3 frontier_cli.py bench 9 /path/to/cc580.zip /path/to/calgary --output restore9 > run9.json
python3 frontier_cli.py check 9 --receipt run9.json
python3 frontier_cli.py bench 10 /path/to/cc580.zip /path/to/calgary --incumbent restore9 --output restore10 > run10.json
python3 frontier_cli.py check 10 --receipt run10.json
python3 verify_frontier.py 10 restore10 /path/to/calgary
```

Pass `--trace /path/to/bits` to reuse the pinned reference decisions.
Rounds 2 through 9 accept `--signals /path/to/signals` for the verified
576,719,872-byte forecast capture. Round 10 takes its packet from the
hash-checked round 9 program and regenerates the embedded headers. The
builder refuses unexpected control hashes or stream mismatches.

## Discovering Calgary program parameters

[discovery.py](discovery.py) evaluates 72 full Linux x86-64 ELFs. The
control must reproduce the 578,637-byte composition winner by SHA-256.
Use the prior pinned 2010 archive, sorted Calgary manifest and the same
compiler environment. Run in isolation because this builds third-party
source and executes generated readers. Supply a fresh output filename.

```sh
python3 discovery.py bench /path/to/cc580.zip /path/to/calgary --output restore > run.json
python3 discovery.py check run.json
python3 discovery.py check discovery.json
python3 -m unittest -v test_discovery
```

Without a trace the builder runs the pinned 2010 decoder to capture
its decisions. To reuse a verified capture pass `--trace /path/to/bits`.
The pinned trace and corpus checks, arithmetic recode and interval
validation are inherited from the region experiment. The experiment
keeps embedded numerical headers, the mixed reader and the same main
and side streams as the preceding winner. No training data or search
code is required at replay.

### Four axes

1. **Schedule.** For each probability law, compare the composition preset
   with one [learned plan](discover_plan.cpp). Each record allows zero
   or one cut at sample 64 + 128i, with at least 64 samples on each side.
   For each run, fit all combinations of orders 6, 12, 20 and 28 and
   inverse forgetting losses 16, 32, 64 and 128. The loss sums 28 minus
   log2 of each quantized interval width in slots. Reject unstable fits.
   A split pays 24 proxy bits. The planner starts a fresh scale on each
   side while scoring. The real coder carries the scale across a cut
   within a record. The final price replaces all estimates with measured
   bytes including the compiled schedule. Plans use 25 record headers.
2. **Distribution.** Enumerate three symmetric laws in
   [composition.h](composition.h). For standardized error z, set
   u = z / sqrt(a + z²), with a = 1, 2.56 or 4.84. The responses are
   1/2 + u/2, 1/2 + u(3 − u²)/4 and 1/2 + u(15 − 10u² + 3u⁴)/16.
   The latter two clamp the probability and use a scale update rate
   of 1/8 with errors capped at five scales. The control uses 1/16
   and six scales. Each choice includes both shape and scale adaptation.
3. **Spatial neighborhood.** Compare the original 20-context raster
   model to three new combinations. For i = 2, 3, 4, add a window
   ending 2i bits to the right at a lag of 2^i rows and generate
   cross-row and diagonal keys from the local windows. The first four
   row lags stay in the model. Only the modified keys change.
4. **Executable masks.** For each normalized reader including its 4,800
   header bytes, score all 64 historical bits against each of eight
   output bits by absolute covariance scaled by sample count squared.
   For equal scores, prefer the lower bit index. Keep the first 24
   masks fixed. Compare the original last eight with replacements
   retaining the four or twelve highest scores per output bit. All
   selected mask constants are in the bootstrap.

The row number is 18 × neighborhood + 6 × law + 3 × learned + mask.
Ten specialist streams were independently decoded. All 24 inner
ELFs were wrapped three ways and checked against their original bytes.
[Discovery.lean](Discovery.lean) proves finite score selection, split
coverage, additive fit bounds, response symmetry, reserved-slot
separation given monotone rounding, causal offsets and the mask exchange
bound. The generated proof checks the three record layouts and covers
every row, price sum, lower bound and attaining choice together with the
previous certificate. The finite universe includes the generated plans
and banks. It excludes arbitrary schedules, distributions, spatial
expressions and masks beyond these candidates. Floating-point fitting,
the compiler and measured lengths are trusted inputs. Offline checking
rechecks the proof and receipt consistency without executing the ELF.

### Results

[discovery.json](discovery.json) contains the per-row prices, learned
schedules, mask words, hashes and CPU timings. These are the complete
file sizes with the seed masks. Both alternatives lost on every row
by 96–132 and 268–297 bytes respectively.

| Law and plan | Original raster | (4, 4) | (8, 6) | (16, 8) |
|---|---:|---:|---:|---:|
| 0 preset | 578,637 | 578,498 | 578,638 | 578,716 |
| 0 learned | 578,177 | 578,054 | 578,170 | 578,234 |
| 1 preset | 578,605 | 578,441 | 578,577 | 578,638 |
| 1 learned | 578,184 | 578,073 | 578,179 | 578,247 |
| 2 preset | 578,560 | 578,403 | 578,540 | 578,624 |
| 2 learned | 578,120 | **578,015** | 578,125 | 578,213 |

The newly fitted 37-run plan for law 2 wins at index 33. Relative to
the previous winner, numerical samples save 552 bytes and the picture
saves 157. The packed reader grows by 87, leaving 622 bytes saved.
The law 0 learned alternative is only 39 bytes larger. Replacing
the winning plan with the preset at fixed law and neighborhood costs
388 bytes. These conditional differences cannot be added together.

| Winning component | Bytes |
|---|---:|
| Main arithmetic stream | 500,712 |
| Side information | 5,702 |
| Numerical samples | 38,077 |
| Raster | 20,202 |
| Packed reader with header data and learned schedule | 11,626 |
| Bootstrap including masks and ELF overhead | 1,696 |
| **Standalone executable** | **578,015** |

### CPU accounting and replay

The two searches agreed on all plans, masks, streams, inner images,
executable sizes and hashes. The winning ELF ran with an empty environment
and reproduced the 14 files in manifest order by direct comparison of all
3,141,622 bytes. Its output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Only the winner underwent standalone corpus replay. Replay used
351.464 wall seconds with a reported peak process RSS of
594,104 KiB.

| Phase | CPU seconds |
|---|---:|
| Inclusive search, compilation, checks and selection | 115.126569 |
| Lean union certificate | 26.972509 |
| Standalone replay and byte comparison | 351.169564 |
| **Total with cached trace** | **493.268642** |
| Prior capture from recursive.json | 518.638288 |
| **Total charging the trace once** | **1011.906930** |

The search includes 9.237 CPU seconds for learning schedules, 11.882
for specialist round trips, 23.336 for inner builds and 63.979 for
wrappers. The remainder covers preparation, mask fitting, selection
and orchestration. CPU timers include child processes. The last
total combines measurements across runs. The receipt uses earlier
price tables as inputs and rechecks their proofs. An additional
rebuild took 140.394001 CPU seconds and an earlier proof check
took 25.415736 CPU seconds outside the benchmark. Exploratory
development and regression tests are excluded.

## Joint numerical, spatial and reader search

[composition.py](composition.py) adds 32 complete x86-64 programs to the
earlier searches below. Use the same pinned 2010 source archive and
Calgary manifest on Linux x86-64. Run in an isolated environment because
the benchmark builds external code and executes generated ELFs. Give
the output a fresh filename.

```sh
python3 composition.py bench /path/to/cc580.zip /path/to/calgary --output restore > run.json
python3 composition.py check run.json
python3 composition.py check composition.json
python3 -m unittest -v test_composition test_regions test_recursive test_joint test_grammar
```

Pass `--trace /path/to/bits` to reuse a previously captured decision
stream. The builder checks its hash and interval-decodes the retained
stream. It checks the ten specialist streams by round trip and checks
each bootstrap against its whole inner ELF before selecting by length.
The output is the concatenation in sorted filename order. Checking a
receipt offline regenerates the Lean price proof and checks the recorded
winner, output digest and timing arithmetic. Only a benchmark executes
the program. The experiment fails closed if the new rows cannot match
or improve the pinned previous minimum.

### Grammar

The [Mills entry](https://mattmahoney.net/dc/calgary.html) informed
the numerical segment preset and executable history masks. The program
builds from MinArc code, the pinned 2010 archive and the Calgary data.
It needs no Mills executable, training file or external tables at replay.
The new grammar uses the region search's main arithmetic stream, side
information and normalized branch targets. Each bit below selects a
different part of the program. All 32 combinations were measured.

| Index bit | Clear | Set |
|---|---|---|
| 4 | 12 raster contexts | 20 contexts spanning up to eight prior rows |
| 3 | Order 16 and decay 0.995 per record | 35 segments with local orders and decay |
| 2 | Binary residual rANS | Direct 28-bit rANS over physical cells |
| 1 | Code header deltas in the numerical stream | Transpose them and pack with the decoder |
| 0 | Three-context integer prefix coder | 32 masked contexts and four adaptive weight banks |

Both numerical routes in [composition.h](composition.h) use 24 headers
of 48 words and a 28-word header in record 24 (one-based). The old reader
always used 48. Orders and forgetting factors are fixed by the preset
and included in the reader. The optimizer chooses between schedules.
It does not enumerate arbitrary cuts or fit new orders.

The original regional predictor used a factor of four recursively in its
forecast transform. At high exponents this could map distinct ranks to
the same physical prediction. Its rank residual still carried the exact
answer. The new numerical paths use the base-16 physical grid proved in
Regions.lean and remove unused intermediate cells. Every occupied signed
rank must survive the conversion to a physical value and back. Direct
coding updates the error scale after each sample and uses a heavy-tailed
CDF at adjacent cell midpoints. Each rank gets at least one slot.

Embedded headers occupy 4,800 bytes before prefix compression. They are
charged once in the packed reader. The branch filter stops before the
headers. The arithmetic side channel remains in the payload. The mixer
runs before Linux replaces the bootstrap with the inner image, so its
temporary tables are absent during corpus reconstruction.

### Measured costs

[composition.json](composition.json) includes separate timings and hashes.
The table follows one path through the search. Changing the order can
change individual savings.

| Program | Complete bytes | Saved at this step |
|---|---:|---:|
| Previous regional minimum | 583,189 | |
| New sample grid, header layout and baseline reader (0) | 581,985 | 1,204 |
| Segmented prediction (8) | 581,478 | 507 |
| Direct numerical intervals (12) | 581,398 | 80 |
| Headers with reader (14) | 580,931 | 467 |
| Multiscale raster (30) | 580,016 | 915 |
| Mixed prefix (31) | **578,637** | **1,379** |

The winning file contains 500,712 main bytes, 5,702 side bytes, 38,629
numerical sample bytes, 20,359 picture bytes, 11,539 packed reader bytes
including headers and 1,696 bootstrap bytes including ELF overhead.
Reverting only segmentation costs 379 bytes. Reverting only direct
intervals costs 253, moving headers back costs 618, reverting spatial
contexts costs 920 and reverting the mixer costs 1,379. These ablations
are conditional on the other four switches.

[Composition.lean](Composition.lean) proves the compact grid inverse,
reset and update identities, causal raster bounds, positive CDF slots
given monotone rounding, unique cell selection, the rANS inverse,
interval selection, header address uniqueness, placement and price
coverage. The generated proof reads the segment preset, checks its
bounds and total, and joins the price minimum to the earlier regional
certificate. The earlier sets are retained as a union. There is no
cross product with every historical reader. These are mathematical
models with measured prices. The proofs assume compiler and CPU
behavior, including floating-point arithmetic. They do not verify
native execution or cover all possible x86-64 programs.

### Replay and CPU accounting

The two builds agreed on all 32 ELF sizes and hashes. The selected
standalone ELF ran with an empty environment in a temporary directory
and reproduced all 3,141,622 bytes by direct comparison. SHA-256 of
the output was `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
The replay used 332.752 seconds elapsed with a reported peak
process RSS of 593,848 KiB. Only the winner underwent a
full standalone replay.

| Phase | CPU seconds |
|---|---:|
| Inclusive search and selection with cached trace | 71.702606 |
| Lean union proof | 20.907165 |
| Standalone replay and byte comparison | 332.122987 |
| **Total with cached trace** | **424.732758** |
| Pinned trace preparation, build and capture from recursive.json | 518.638288 |
| **Total with one trace capture** | **943.371046** |

The inclusive search covers input checks, recoding, ten specialist
round trips, 16 reader builds and 32 wrapper builds with inner image
checks. CPU costs add across processes, even where phases overlapped.
The trace-inclusive total combines measurements from different runs.
Earlier price receipts are inputs, with their proofs rechecked here.
Additional validation outside the benchmark included an independent
rebuild (68.805587 CPU seconds) and a preliminary price proof (30.520309
CPU seconds). Prototype development and regression tests are excluded.
No external trace, proof, compiler or receipt is required by the ELF.

## Region-specific x86-64 readers

[regions.py](regions.py) extends the recursive Calgary experiment with a
bounded search over numerical records, packed images and branch targets.
Use Linux x86-64, the pinned inputs and the build tools described below.
Run in a disposable environment because the benchmark compiles third-party
code and executes generated readers. Supply a new output path.

```sh
python3 regions.py bench /path/to/cc580.zip /path/to/calgary --output restore > run.json
python3 regions.py check run.json
python3 regions.py check regions.json
python3 -m unittest -v test_regions test_recursive test_grammar test_joint
```

Without a cache the bench command captures the 2010 decisions. To reuse a
previous capture add `--trace /path/to/bits`. The exact trace SHA-256 is
pinned. The region splitter verifies all 22,947,440 labels against the
reference arithmetic stream. It checks that the transformed geo and pic
labels are their actual bytes preceded by a zero flag. It then recodes and
independently interval-decodes each retained subsequence. A reader using
separate geo with the original picture model advances the original model
through the regenerated geo bytes. This preserves the history needed
to decode pic. The decoder does not require the trace or input files.

### Bounded choices

* [Numerical representation](numeric.h) separates 48-word headers from
  sample runs in repeating 1,394, 1,394 and 320-word records. The last
  record is partial. Headers use XOR against the preceding header. The
  signed sample grid has seven base-16 exponents. The builder checks the
  entire numerical round trip. This specialized reader assumes the pinned
  Calgary input.
* The adaptive predictor uses recursive least squares with four or 16
  past samples, reset per record. It learns either signed ranks or physical
  sample values. Both routes code zigzag rank residuals. The forgetting
  factor is 0.995 and the initial diagonal is 0.01.
* [Spatial prediction](../../core/sfx/raster.h) offers the original 2010
  stream, the existing 216-byte raster model or a wider raster model.
  The wider model increases log-odds table radius from 2,048 to 3,840,
  uses 1,024 local banks indexed by ten neighborhood bits and doubles
  the weight update rate. Its switch is local to the experiment.
* Each separate numerical stream can use binary arithmetic coding or
  byte-renormalized rANS with 4,096 slots. Both use the same forward
  adaptive counts. An rANS encoder stores events during construction
  and emits them in reverse. The reader regenerates the counts forward.
* The prefix filter accepts near call and jump byte patterns with targets
  inside the prefix and stores big-endian targets. [The bootstrap](prefix.c)
  recovers little-endian relative displacements. A complete inner-ELF
  comparison rejects ambiguous rewrites before the candidate can win.

The 2010 base uses its reference probabilities and one three-context
bootstrap. Nine geo routes × three picture routes × two filter choices
give 54 complete files. The older grammars remain eligible through their
previous certificates. This is a union with an overlapping control.
The new switches are not crossed with every historical reader or stack.

[Regions.lean](Regions.lean) proves sample-grid identities, residual and
predictor-update recovery, causal window bounds, the rANS state inverse,
byte refill and branch displacement recovery. The generated checker
rechecks the earlier certificates and proves coverage, component sums,
attainment and a lower bound over the union. It assumes the measured
lengths. It does not verify compiler behavior, floating-point training
or Linux execution in Lean. The offline check uses the receipts. Only
the benchmark executes the selected program.

### Full Calgary results

The [receipt](regions.json) records both filter choices. The following
are complete executable sizes with normalization enabled.

| Numerical route | Original pic | Raster | Wide raster |
|---|---:|---:|---:|
| Original stream | 584,508 | 588,067 | 584,515 |
| Rank 4, arithmetic | 583,961 | 587,479 | 583,922 |
| Rank 4, rANS | 583,939 | 587,462 | 583,892 |
| Rank 16, arithmetic | 583,827 | 587,372 | 583,805 |
| Rank 16, rANS | 583,803 | 587,347 | 583,788 |
| Physical 4, arithmetic | 583,565 | 587,048 | 583,495 |
| Physical 4, rANS | 583,520 | 587,058 | 583,494 |
| Physical 16, arithmetic | 583,293 | 586,791 | 583,216 |
| Physical 16, rANS | 583,238 | 586,756 | **583,189** |

The wide raster costs seven extra bytes with the original geo stream.
With physical order 16 and rANS the same change saves 49 bytes. That
interaction is why the optimizer compares complete programs. The two
leading entropy coders have identical geo lengths. The winner saves
27 bytes on its packed reader.

| Winning component | Bytes |
|---|---:|
| Main arithmetic stream | 500,712 |
| Side information | 5,702 |
| Numerical records | 41,471 |
| Picture | 21,378 |
| Compressed ELF prefix | 13,047 |
| Bootstrap including ELF overhead | 879 |
| **Total** | **583,189** |

### Verification and CPU accounting

Two builds matched on every executable size and SHA-256. The selected
ELF ran in an empty working directory with an empty environment and
recovered all 3,141,622 bytes, compared byte for byte. Output SHA-256
was `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
The runner reported 306.971 seconds elapsed and 593,740 KiB peak process
RSS for that replay. Only the winner completed a standalone replay.

| Successful measured phases | CPU seconds |
|---|---:|
| Search including recoding, compilers, links and checks | 51.038730 |
| Selection | 0.002795 |
| Lean certificate | 15.895039 |
| Standalone replay | 304.123434 |
| **Total with cached trace** | **371.059998** |
| Prior trace preparation, build and capture from recursive.json | 518.638288 |
| **Total charging trace once** | **889.698286** |

The receipt's phase_cpu_s sums individual timers. The table uses the
inclusive search timer to include orchestration between those timers.
The second total combines measurements across runs. It assumes existing
historical price receipts and rechecks their proofs. No trace, compiler
or certificate is shipped with the program.

Additional development costs outside this benchmark include the first
build pass (51.566 CPU seconds across timed phases), exploratory trials
(11.100 recorded child CPU seconds) and three memory-interrupted replays.
One interrupted replay recorded 100.687 CPU seconds. The other two ran
for about 232 and 162 wall seconds without CPU receipts. Complete session
CPU including retries and regression tests is unknown.

## Recursive reader search

[recursive.py](recursive.py) adds a family based on the
[July 2010 entry](https://mattmahoney.net/dc/cc580.zip) to the bounded
joint grammar. This is a Calgary transcode experiment. Its only runtime
input is its own Linux x86-64 executable. The two old contest archives are
required at build time. No third-party source or payload is checked in.

### Reproduction

Use the Python, GCC 14.2, GNU ld 2.44 and Lean 4.19 setup below. Run the
bench command in a disposable Linux environment. It compiles hash-pinned
third-party C++ and runs generated code. The packed readers require
Linux memfd_create and execveat with executable memfds enabled. Output
goes to a new path. The command-line benchmark runs sequentially.

```sh
python3 recursive.py check recursive.json
python3 -m unittest -v test_recursive test_grammar test_joint
python3 recursive.py bench /path/to/cc580.zip /path/to/cc589.zip /path/to/calgary --output restore > new.json
python3 recursive.py check new.json
```

### Five extensions

1. **Adaptive calibration.** The 2010 decoder uses two error histories,
   hierarchical mixers and adaptive probability maps. The optional extra
   calibration in [post.h](post.h) uses the last three large-error flags
   and 64 bins of the reference probability to select a shrunk estimate.
2. **Recursive prediction.** An optional two-level correction indexes each
   table with the previous layer's probability and two recent history
   bits. Only previously decoded labels update the tables.
3. **Generated state.** The 2010 base includes dynamic Markov splitting.
   An optional second structure grows a suffix tree from observed labels,
   descending at most 15 edges and allocating at most 32,768 nodes. New
   edges require 16 observations. No learned state is serialized.
4. **Compressed reader.** [prefix.c](prefix.c) arithmetic-codes the entire
   ELF prefix, including headers, native instructions and initialized
   data. A standalone bootstrap restores that prefix, appends the intact
   packet and asks Linux to execute the reconstructed ELF. A build-time
   verification version instead outputs the inner ELF for byte comparison.
5. **Joint search.** Cross the eight combinations of extra predictors and
   the previous winning reader with 21 choices of wrapper. These include
   raw delivery, four one-pass settings and all 16 ordered two-pass pairs.
   Each pass uses contexts of length zero up to one, two, three or four
   preceding bytes. A second pass compresses the entire new prefix. File
   size includes every bootstrap and all packet bytes once. No selector
   or certificate is needed by the winner.

[Recursive.lean](Recursive.lean) proves bounds for the counters and
calibration, layer causality, safe fresh indices, the SSE2 rounding
identity, the range split, conditional wrapper composition and complete
coverage of the 189 rows. The checker replays the preceding ledger and
instantiates a minimum theorem for the union of the 320 previous layouts
and these 189 rows. The direct old control overlaps the prior search.
Only that control gains wrapper choices among the earlier configurations.
The theorem uses measured component lengths. Compiler correctness, the
decoder implementation and Linux execution remain empirical. The
offline checker verifies the price certificate and metadata, while the
benchmark performs reconstruction.

### Full Calgary result

The [receipt](recursive.json) gives complete prices and SHA-256 hashes.
Each payload includes the unchanged 5,702-byte side stream. The first
eight rows share the native 2010 predictor. A, R and T enable additional
calibration, recursive correction and generated suffix-tree states.

| Reader | Payload | Raw ELF | Best single pass | Best double pass |
|---|---:|---:|---:|---:|
| 2010 | 572,282 | 590,818 | 584,934 | 586,206 |
| A | 572,276 | 591,036 | 585,085 | 586,379 |
| R | 572,355 | 591,115 | 585,175 | 586,469 |
| A + R | 572,438 | 591,326 | 585,361 | 586,672 |
| T | 576,026 | 594,786 | 588,834 | 590,103 |
| A + T | 576,082 | 595,034 | 589,011 | 590,321 |
| R + T | 576,176 | 595,096 | 589,098 | 590,381 |
| A + R + T | 576,256 | 595,336 | 589,302 | 590,582 |
| 2006 control | 582,142 | 604,487 | 596,332 | 597,704 |

The winner uses the 2010 base and one pass with three contexts.
The main stream takes 566,580 bytes and the side stream takes 5,702.
The bootstrap occupies 799 bytes and its encoded ELF prefix takes 11,853.
The 18,536-byte inner prefix is reconstructed at runtime. Total on
disk is **584,934 bytes**. Calibration alone saves six payload bytes
but increases the best complete image by 151 bytes.

Every 2010 stream passed independent interval decoding against all
22,947,440 recorded decisions. The reference probe and the winning
standalone ELF both recovered 3,141,622 manifest-checked bytes. We
reused the concurrent standalone replay only after matching the
complete executable and output hashes. The 180 wrapper builds each
checked exact recovery of their immediate inner ELF. Other predictor
variants were priced and interval-tested without separate full native
replays.

| Measured phase | CPU seconds |
|---|---:|
| Input checks and tool builds | 5.241 |
| Reference replay and trace | 515.821 |
| Re-encoding | 15.904 |
| Independent interval decoding | 18.694 |
| Native readers including control | 8.445 |
| Compression, linking and wrapper checks | 60.500 |
| Selection and hash check | 0.004 |
| Combined Lean certificate | 6.866 |
| Standalone reconstruction and byte comparison | 327.000 |
| **Total timed phases** | **958.475** |

Replay took 327.546 wall seconds with a process high-water mark
of 591,936 KiB. The staged benchmark overlapped jobs.
CPU sums use process and reaped child user plus system time. They exclude
development trials, regression tests, orchestration outside timed sections
and the earlier grammar benchmark whose receipt is rechecked. Running
the sequential CLI also records an overall measurement.

## Bounded joint grammar and minimum certificate

[grammar.py](grammar.py) expands the joint search below. The input is the
pinned May 2006 archive and the output is one Linux x86-64 executable.
The objective is complete file size. CPU time is measured separately.
The grammar freezes the archive transform, probability arithmetic, compiler
flags and two-segment linker. It does not range over arbitrary x86 programs,
other payload encodings, permutations of files, or different linker scripts.

A program chooses these settings at build time.

* Apply zero through eight toggles to the original predictor. Bits 0–3
  toggle token exchange, early history snapshot, sparse contexts and
  picture contexts respectively. Only toggle parity survives. Eight is a
  syntax bound, and even four suffice to reach all masks.
* Select May, quarter April, half April, April or text-only April calibration.
* Select compact loops or the original unrolled banks.
* Place the packet at the end of read-only constants or after initialized
  writable data. Both use a single copy of the main and side streams.

There are 87,381 edit words and 1,747,620 spellings including the other
choices. They reduce to 16 masks × 5 calibrations × 2 readers × 2 layouts.
The compiler sees only the normalized settings. No edit log, selector,
reference decoder, teacher trace or certificate is needed at runtime.

[Grammar.lean](Grammar.lean) proves five claims.

1. Every legal program maps to one of 160 template rows and a layout.
   Each index is reachable, with distinct indices for distinct templates.
2. Edits commute and duplicate edits cancel. Canonicalization preserves
   any compiler output that depends only on the index and placement.
3. Prefix, initialized data, main stream and 5,702 side bytes bound the
   file size from below. Padding adds between zero and 31 bytes.
4. When the floor strictly exceeds the incumbent, both layouts lose.
   Equality remains in play.
5. An ordered complete ledger, a checked witness and the branch checks
   imply a minimum over the entire grammar. Given an exact witness this
   also implies a minimum among the programs that reconstruct correctly.

The checker generates a concrete Lean theorem from [grammar.json](grammar.json).
Compiled section lengths and stream sizes are measured inputs. The optimizer
separately relinks all 320 leaves and checks every size, the minimum and all
ties. The earlier 32 prices in joint.json are checked separately in Lean.
The compiler, the measurements and Linux execution remain outside the proof.

The benchmark uses all 14 manifest-checked files. Seven pairs share the
first 13 files by forking a capture process immediately before pic. The
other two captures are the independent original and picture control.
Both fork outputs must reproduce pic, including the final transformed
decision group. Each stream gets an independent arithmetic decode using
the recorded probabilities for all 22,947,440 decisions. Only the selected
ELF needs to execute unaided. The receipt records that byte comparison,
while an offline price check cannot repeat it.

Use the prerequisites below in a disposable Linux environment. The bench
command compiles and executes third-party code from the hash-pinned archive.
The CLI runs sequentially. Use a new output path and allow at least 1 GiB
of scratch space. Add the same optional Rattle arguments as for joint.py.

```sh
python3 grammar.py check grammar.json
python3 -m unittest -v test_grammar
python3 grammar.py bench /path/to/cc589.zip /path/to/calgary --output restore > new.json
python3 grammar.py check new.json
```

### Measured minimum on full Calgary

The only winning normalized choice was the original May probabilities,
compact bank loops and packet after initialized data. The previous
604,489-byte tie disappears. The same packet before alignment needs
18 padding bytes. Moving it after the data leaves 16. All 3,141,622
stdout bytes matched the concatenated corpus in manifest order.

| Component | Bytes |
|---|---:|
| Main arithmetic stream | 576,440 |
| Side stream | 5,702 |
| Machine code | 19,594 |
| ELF and program headers, initial gap | 256 |
| Constants and remaining prefix padding | 1,318 |
| Segment alignment | 16 |
| Initialized data | 1,161 |
| **Complete executable** | **604,487** |

The virtual segment gap and zero-filled BSS use no file bytes. The search
excluded 158 of 160 rows before final linking. Verification linked all
320 configurations, found 320 distinct image hashes and agreed with every
price. Rattle dispatched all 5,373 winner instructions. This checks dispatch
coverage and does not establish end-to-end instruction semantics.

| Successful benchmark phases | CPU seconds |
|---|---:|
| Corpus, archive, capture and recoding tool builds | 37.101 |
| Predictor captures including both picture paths | 2,156.498 |
| Trace assembly and encoding | 33.192 |
| Independent interval decoding | 37.394 |
| Compile and measure templates | 172.102 |
| Search and link surviving layouts | 0.313 |
| Full independent link check | 9.307 |
| Lean ledger and proofs | 3.439 |
| Instruction lift and dispatch | 2.981 |
| Winner replay and byte comparison | 307.806 |
| **Sum of timed phases** | **2,760.132** |

GCC 14.2, GNU ld 2.44 and Lean 4.19. The measured run overlapped stages.
It reused the provisional replay after matching the selected ELF hash
and the expected output hash. Replay took 323.089 wall seconds.
Phase measurements include user and system time of the process and
reaped children. Wall times overlap and process high-water marks are
not additive. The receipt lists extra provisional build and input work
separately. The initial over-parallel capture was interrupted and its
partial traces discarded. Its CPU time was unavailable. The phase sum
excludes that attempt, test runs and orchestration outside timed sections.
A fresh sequential CLI run also reports overall cost.

## Joint Skibiński and Rhatushnyak search

[joint.py](joint.py) compares the two historical families under a single
Linux x86-64 stdout contract. It transcodes an existing Calgary archive.
It cannot encode arbitrary input. It consumes the two original contest
downloads at build time and uses the local Calgary files as a verification
oracle. A saved ELF has no file inputs or external reader. No contest
source, archived data, temporary traces or executables are in the repo.

Run in a disposable Linux environment. The tool compiles and executes
third-party C++ after checking pinned archive and source hashes. Use the
historical prerequisites below, GCC 14.2, Lean 4.19 and pyppmd 1.3.3.
Allow room for at least two 137,684,640-byte temporary traces and the
candidate images. The CLI runs phases sequentially. For the optional
dispatch audit add `--rattle "$lib"` as described below.

```sh
python3 -m pip install -r requirements-x86.txt pyppmd==1.3.3
python3 joint.py /path/to/pc.ha /path/to/cc589.zip /path/to/calgary --output restore > receipt.json
lean -DwarningAsError=true Joint.lean
python3 -m unittest -v test_joint
```

### How the search works

The [April 2005 reader](https://mattmahoney.net/dc/pc.ha) supplies
the comparison baseline and the design of several alternatives. The
[May 2006 archive](https://mattmahoney.net/dc/cc589.zip) supplies the
base decision stream, 224-word dictionary, 256 counters, follower
histories, line endings, file order and rolling picture states.
The source adapter packs the counters into 1,066 bytes, reconstructs
dictionary pointers and embeds offsets for all 14 files. The compact
reader applies the earlier Skibiński adapter's ordered bank loops to
the twelve mixers, nine character maps and five calibration tables.
Only the first eight of those nine maps participate in the snapshot,
as in the May source.

The six rows are unchanged prediction, four independent modifications
and all four together. Cross these with five final probability choices.
The five changes under study are:

1. Exchange raw byte codes 128 and 129 in the first ten files before
   prediction and invert the exchange before the original transforms.
   This tests a restricted renaming of the token alphabet.
2. Save character history after the first book instead of the second.
   File order and the line-ending stream stay fixed.
3. Restore Skibiński's serial hash operand for one sparse context and
   his first long-range sparse weight, keeping the added follower contexts.
4. Use Skibiński's final calibration formula on the May feature values,
   alone, in text mode, or with a quarter or half weight. Every updated
   probability is consumed at the next decision, including at boundaries.
5. Substitute two Skibiński byte neighborhoods in the picture predictor
   while retaining the three rolling bit patterns across four scanlines.

Each row runs a complete predictor pass and checks its reconstructed
output. A second pass over its recorded probabilities builds five real
arithmetic streams. The two final formulas can share a pass because
the state update uses the observed label independently of the blend.
The original arithmetic stream must be reproduced byte for byte.
The original 5,702 side bytes are appended to each stream. Each linked
ELF embeds exactly one program and stream. Its measured price includes
all headers, constants, tables, alignment and executable code.

### Full Calgary results

[Measurements](joint.json) give complete ELF prices in bytes. Columns
denote the Skibiński formula's weight. Text uses it only for text-mode
updates. The last row at 50% is the designated five-change hybrid.

| Predictor | 0% | 25% | 50% | 100% | Text |
|---|---:|---:|---:|---:|---:|
| Compact May | 604,489 | 604,617 | 604,617 | 604,617 | 604,521 |
| Token exchange | 604,617 | 604,713 | 604,713 | 604,681 | 604,649 |
| Earlier snapshot | 604,969 | 605,097 | 605,097 | 605,065 | 605,001 |
| Sparse | 604,585 | 604,681 | 604,681 | 604,681 | 604,617 |
| Picture | 604,489 | 604,649 | 604,649 | 604,617 | 604,553 |
| Combined | 605,033 | 605,161 | 605,161 | 605,129 | 605,097 |

| Standalone replay | Payload | Code | Other | Total | CPU seconds |
|---|---:|---:|---:|---:|---:|
| Skibiński control | 592,292 | 19,046 | 3,262 | 614,600 | 277.65 |
| Rhatushnyak control | 582,142 | 20,680 | 2,723 | 605,545 | 297.83 |
| Compact May | 582,142 | 19,594 | 2,753 | 604,489 | 296.79 |
| Picture hybrid | 582,155 | 19,594 | 2,740 | 604,489 | 245.33 |
| Five-change hybrid | 582,720 | 19,691 | 2,750 | 605,161 | ≈292.90 |

The first minimum wins ties. The 1,056-byte improvement over the May
control comes entirely from the reader. The picture hybrid adds 13
payload bytes and leaves 5 bytes of alignment padding instead of 18.
The five-change variant adds 578 payload bytes and 94 non-payload
bytes relative to the compact reader.

Every stream passed independent interval decoding against all
22,947,440 captured decisions. That validation uses recorded probabilities.
The five programs above also executed unaided in empty directories
and reproduced all 3,141,622 manifest-checked bytes. The other 27
executables were priced only. Rattle dispatched every instruction in
the compact and picture readers (5,373 each) and combined reader (5,409).

[Joint.lean](Joint.lean) proves the byte involution, prefix checkpoint
identities, serial consumption, label-conditioned blend law, arithmetic
split and midpoint properties, and scanline and rolling-bit identities.
The CLI checks the ordered 6 × 5 grid and minimum including both controls
in Lean. These are abstract proofs with measured inputs. Source adaptation,
the compiler, ELF execution and the historical models remain empirical.
The search does not cover every subset, alternative ordering or x86 program.

Measured phases consumed approximately 2,872.10 CPU seconds including
1,410.50 for the five standalone replays. Repeated builds bring the
total to about 2,876.80. That includes preprocessing and probe compilation,
six captures, arithmetic encoding, interval validation, linking, instruction
lifting, the three dispatch audits and Lean. The staged benchmark used
overlapping processes. The combined reader's raw CPU counter included
21.93 seconds of separately timed encoding and linking in another thread.
The table and phase sum subtract those costs once. The receipt preserves
the raw reading. High-water memory counters include prior children.
These single-run timings under different loads do not establish speed
rankings. Development, dependency installation, report writing and unit
tests are outside the benchmark.

## Historical target — PAsQDa, April 2005

The [Calgary leaderboard](https://mattmahoney.net/dc/calgary.html) lists
Alexander Rhatushnyak at 608,980 bytes in December 2004 without an archive
link. The next smaller linked entry is Przemysław Skibiński's
[pc.ha](https://mattmahoney.net/dc/pc.ha) at 603,416 bytes. Its decoder
credits Mahoney, Rhatushnyak and Skibiński.

[historical.py](historical.py) imports this single pinned entry. It is
a research comparison for a fixed target. It cannot encode a new
corpus. The repository contains the adapter and measurements only.
Supply the original file locally. Requirements are those for the x86
search plus libarchive with RAR support. The command compiles historical
third-party C++ and runs the resulting images. Use a disposable Linux
x86-64 environment. Hash checks reject different inputs before extraction.
The names in the archive are never used as output paths.

```sh
python3 historical.py /path/to/pc.ha /path/to/calgary --output restore
lean -DwarningAsError=true Historical.lean
```

Add `--rattle "$lib"` for the semantic dispatch audit described below.
The program writes the 14 files to stdout in manifest order, without a
directory. Each build must match the manifest-checked concatenation
before the smaller image may be saved. No clock, compiler, archive
utility, input files or shared libraries are needed at replay.

### Translating the score

The HA envelope occupies 55 bytes. Its stored members are a 10,875-byte
RAR containing the 39,773-byte C++ source and a 592,486-byte PAsQDa
archive. The latter includes a 194-byte directory, replaced here by
a compiled offset and size table. The retained 592,292 bytes include
the side stream for line endings and its length. Native code uses 32-bit
model words, a private output buffer, anonymous zero-filled mappings,
and Linux write and exit syscalls. Model order and output order differ.
For example, book2 is decoded first and the character model saves a
snapshot afterwards. The picture uses a dedicated model. These choices
are potential experiments for MinArc's general encoder. This comparison
does not isolate their individual contributions.

The two builds differ only in table representation. One keeps 256
20-byte counter entries and a dictionary pointer table. The other
uses seven bytes per counter, including four byte transitions, two
ten-bit counts and two two-bit probability indices. It also reconstructs
pointers to 223 consecutive NUL-terminated words. [Historical.lean](Historical.lean)
proves the count and index packing identity, disjointness of ordered
intervals and the reported byte arithmetic. Checks of compiler output,
the dictionary implementation and complete reconstruction are empirical.

### Staged results

[Receipts](historical.json) cover two standalone programs and their
replays in empty working directories. GCC 14.2 produced byte-identical
images on rebuild. Every size includes headers, executable code, embedded
data, alignment and tables. Additional work memory is allocated at runtime.

| Program | Stream | Code | Other ELF | Total | Build CPU (s) | Audit CPU (s) | Replay CPU (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original tables | 592,292 | 23,754 | 8,434 | 624,480 | 1.52 | 2.84 | 272.29 |
| Packed tables | 592,292 | 23,956 | 3,408 | 619,656 | 1.22 | 1.94 | 253.91 |

Rattle dispatched 6,501 and 6,550 instructions respectively. Both
reproduced all 3,141,622 bytes. Single runs overlapped with other work.
Each build time includes extraction, adaptation and instruction lifting.
The data was supplied by the historical archive, so no encoder was run.
An additional hosted port reproduced the 14 files separately in 169.06
CPU seconds. That diagnostic and test-suite costs are outside the table.

Relative to the 632,288-byte CompactSwitch program, the packed version
saved 30,776 stream bytes and spent 18,144 more on its reader, a net
12,632-byte improvement. This is a smaller witness for the same Linux
stdout contract, subject to any separately imposed time and memory
limits. It remains 16,240 bytes above the historical HA price, which
allows an external unpacker and compiler.

### Sharing predictor code

[predictor.py](predictor.py) searches the same packed reader and 16
scheduled GCC builds. Use the historical prerequisites and Lean 4.19.
The command needs the two input paths only at build and verification time.

```sh
python3 predictor.py /path/to/pc.ha /path/to/calgary --output restore > receipt.json
lean -DwarningAsError=true Predictor.lean
python3 -m unittest -v test_predictor
```

[The lowering pass](pasqda/schedule.py) replaces 49 unrolled sparse
and picture contexts with four-byte rows. Each byte selects a field,
consumes the next serial byte (255), or terminates the row (0).
A shared loop accumulates 32-bit hash contributions in slot order.
The pass also groups repeated character, record, word and analog map
operations, schedules twelve mixers separately for prediction and
learning, and loops over five calibration tables. It targets only the
hash-pinned source. No predictor parameters are trained.

[Measured prices](predictor.json) include the entire standalone ELF.

| Reader | Stream | Code | Remaining bytes | Total | Replay CPU (s) |
|---|---:|---:|---:|---:|---:|
| Packed baseline | 592,292 | 23,956 | 3,408 | 619,656 | 253.34 |
| Scheduled, default flags | 592,292 | 19,138 | 3,906 | 615,336 | Build only |
| Scheduled, selected | 592,292 | 19,026 | 3,890 | 615,208 | 228.39 |

Sharing saved 4,320 bytes at default flags. Disabling inlining of
functions called once saved another 128. The net saving is 16.25% of
the original 27,364 non-stream bytes. The executable remains 11,792
bytes above the historical HA package under different replay rules.

Only the baseline and smallest build were replayed. Each reproduced
all 3,141,622 bytes across all 14 files in an empty directory. Separate
diagnostic builds recorded every scaled arithmetic probability and
decoded bit before learning. The two 46,431,728-byte traces matched
byte for byte across 23,215,864 decisions. These decisions refer to
the transformed stream. Diagnostic code and logs are absent at replay.

The 17 builds including instruction lifting took 19.50 CPU seconds.
Rattle (optional `--rattle "$lib"`) resolved all 5,378 selected instructions
in 3.26 CPU seconds. Diagnostic images measured 619,816 and 615,336
bytes, used 2.09 CPU seconds combined to build and 230.61 and 241.89
to replay. The measured phases including both plain replays, target
preparation, Lean and trace comparison consumed 981.38 CPU seconds.
The receipt combines staged runs. Rebuilds matched all 16 candidate
images byte for byte. Wall times overlap and peak memory counters
include previous child processes such as the audit. Single measurements
under concurrent load provide limited evidence about speed. No encoding
cost was measured because the archive supplies the stream.

[Predictor.lean](Predictor.lean) proves the padded row interpreter
preserves hash and serial, ordered bank traversal preserves abstract
state transitions, both mixer schedules visit each slot exactly once,
and equal diagnostic words imply equal decisions. The CLI checks
measured size arithmetic and the finite minimum in Lean, retaining the
baseline on ties. It fails on any selected replay or trace mismatch.
The source rewrite, compiler and instrumented builds remain empirical
links. Equality applies to the observed corpus. This search gives no
lower bound for other x86 programs.

### Five bounded optimality certificates

[five.py](five.py) searches the fixed-stream scheduled reader. Run in
the same disposable environment as the historical experiment with GCC
14.2, binutils, iced-x86, libarchive and Lean 4.19. The instruction
audit uses the optional Rattle environment described below.

```sh
python3 five.py /path/to/pc.ha /path/to/calgary --output restore > receipt.json
lean -DwarningAsError=true Five.lean
python3 -m unittest -v test_five
```

[Five.lean](Five.lean) supplies the general proofs. The optimizer adds
Lean examples for each linked price, priority function length, scale
encoding, table prefix and observed state count. All builds use the
same 592,292 bytes from the pinned archive. [The ledger](five.json)
records each entire ELF and the exact search order. Its four key fields
are scale (GCC, forced shift, forced multiply), zero test (product,
disjunction), table (dense, one shared test, separate tests) and flags
(default, disable inlining of functions called once). Ties keep the
first key. The baseline key is (0,0,0,1) and the winner is (0,0,1,1).

1. **Instruction.** For EAX with dead flags, shifting by 11 gives the
   same 32-bit result as multiplying by 2048. The shift costs 3 bytes
   against 6. Check the actual bytes at instruction boundaries within
   the priority symbol. GCC also used the shift in the unforced form.
2. **Expression.** A ten-bit count product fits signed 32 bits. Testing
   the product for zero is equivalent to testing either count for zero.
   The shortest priority function in the 36 builds costs 43 bytes,
   using the product and shift. The other guard needs at least 44.
3. **Shared computation.** Three columns have zero prefixes of 217,
   214 and 214 entries. For a shared cutoff, the best possible storage
   is 1,150 bytes. Independent cutoffs reach 1,147. Dense storage takes
   1,792. The adapter reconstructs and checks all 1,792 cells before
   linking sparse tables. The three extra saved bytes buy no further
   reduction in the smallest linked size.
4. **State.** The diagnostic records which counter IDs are queried for
   priority. For zero-sided counts, the priority is a multiple of 256.
   Dividing by 256 in that case and taking the low 11 bits recovers
   the ID. State zero has zero counts. Thus a replacement returning
   the same priority from its code alone needs at least 256 values
   on Calgary, or 8 fixed-width bits. This does not constrain models
   that use external history or preserve only the final probabilities.
5. **Whole program.** All 3 × 2 × 3 × 2 keys occur in the checked
   order. Ten complete images tie at 614,600 bytes. Only one such
   image needs to qualify to establish the minimum for these builds,
   because every other price is at least as large even before testing
   validity. Only the selected and baseline plain images were replayed.

| Standalone ELF | Code | Other | Stream | Total | CPU seconds to replay |
|---|---:|---:|---:|---:|---:|
| Previous | 19,026 | 3,890 | 592,292 | 615,208 | 262.21 |
| Selected | 19,046 | 3,262 | 592,292 | 614,600 | 270.55 |

All 14 manifest hashes and the full 3,141,622-byte concatenation
were checked. Separate instrumented images compared all 23,215,864
probability and bit pairs against the original packed reader. The
selected diagnostic appends a 512-byte state bitmap encoded as 256
16-bit words. Neither logs nor instrumentation ship. Both diagnostic
executables also had to recover the same target.

The staged run used 1,063.72 CPU seconds including 40.82 for the search,
4.21 for Lean and 3.11 for Rattle dispatch of 5,389 instructions.
The ledger separates the baseline rebuild, target loading, pinned data
extraction, diagnostics, replays and trace check. Another 36.46 CPU
seconds for a duplicate search reproduced all image hashes. CPU sums
exclude tests, development and report writing. Phase wall times overlap.
Peak RSS is a process high-water mark including prior children.
No new encoding was performed. A single run with concurrent work is
insufficient for a speed claim.

The proofs take the extracted operands, prices and observations as
inputs. Extraction, compilation, the x86 decoder and corpus execution
remain empirical. The lower bound applies to these 36 linked builds
only. The fixed stream alone gives a weaker bound of 592,292 bytes
under the rule that every stream byte must be stored explicitly.

## Proof-checked address rewrites

Use `--certified` to require a Lean check of each local change, price
all linked images, verify both model finalists and independently replay
the winner. This search uses the 13 compiler profiles and both section
orders from `--x86`. It replaces the earlier experimental flag-scan pass
with a separate exact-address pass. It leaves the other modes unchanged.

```sh
python3 -m pip install -r requirements-x86.txt
lean -DwarningAsError=true Direct.lean
python3 standalone.py --certified original restore
./restore > recovered
cmp original recovered
python3 certified.py /path/to/calgary > measurement.json
```

### Lean processor semantics

MinArc's local kernel uses the repository's Lean 4.19.0 toolchain.
The optional [Rattle bridge](rattle/Bridge.lean) imports
[X86.Isa](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86)
from a separately built, pinned Apache-2.0 dependency under Lean 4.33.1.
The dependency remains in its own checkout. To include the model audit,
use elan with both toolchains installed, or supply the corresponding
Lean executables explicitly. Run the following from this directory.

```sh
sh rattle/prepare.sh /path/to/new-rattle-checkout
export RATTLE_LEAN="$(cd /path/to/new-rattle-checkout/x86-model/x86/lean && elan which lean)"
lib=/path/to/new-rattle-checkout/x86-model/x86/lean/.lake/build/lib/lean
python3 standalone.py --certified --rattle "$lib" original restore
python3 certified.py --rattle "$lib" /path/to/calgary > audited.json
```

The bridge exposes the upstream processor transition and maps exact
instruction bytes to the model's instruction computation. The audit
requires strict decoding of every finalist code record in the stated
long-mode profile. It fails on an ambiguous or unknown form. It also
proves equality of the two effective offsets under the address equation
in Rattle's own working register and execution model. The audit does
not simulate all 3.1 million output bytes in Lean.

Coverage depends on the upstream model. See its
[coverage notes](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86/docs/COVERAGE.md)
and [omitted encodings](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/x86-model/x86/lean/X86/Decode/Unmodelled.lean).
Examples include retired XOP, 3DNow!, some Xeon Phi instructions,
enclave and system-management behavior, and device memory. Complete
raw encoding representation does not imply complete ISA semantics.

### What the local proof checks

[The optimizer](certified.py) finds accumulator loads and stores with a
named absolute address. It labels each site, reassembles RIP-relative
alternatives, and reads both instruction byte strings from the linked
images. The assembler must resolve the displacement. [Direct.lean](Direct.lean)
independently decodes the supported bytes and checks all of the following.

- Original A1/A3 moffs64 and replacement 8B/89 with ModRM 05.
- Same direction and 32-bit or REX.W 64-bit width.
- Identical effective address after sign-extending the new displacement
  and adding the new instruction end address.
- Strict reduction in encoded length.

The proof covers every input register file, flags and little-endian
memory in a flat, nonfaulting model. It composes across sequences with
common intervening state transformations. Instruction pointers denote
relocated control points. This assumes ordinary RAM and no observation
of code addresses or intermediate traps. The compiler, symbol extraction,
relocation of unrelated instructions and correspondence of the rest of
the binary are outside the local proof. Invalid proofs abort the build.
The size certificate is finite. Only finalists need to replay successfully.
The raw code, loader and output system calls remain empirical checks.

### Calgary measurement with Rattle enabled

[Staged receipt](certified.json) for all 14 SHA-256 checked files in
manifest order, 3,141,622 bytes to stdout. Both payloads were freshly
fit and matched the previous bytes. This format has no file directory.
The reader charges cover every ELF byte, including headers, constants,
padding and all decoder code. Packet bytes include all model parameters,
guidance, tags, termination and padding. The encoder, Lean, Rattle and
proof records stay on the build side.

| Model | Code | Other ELF | Payload | Total |
|---|---:|---:|---:|---:|
| OCM1 | 2,073 | 232 | 654,257 | 656,562 |
| CompactSwitch, same layout before | 8,985 | 267 | 623,068 | 632,320 |
| CompactSwitch, after | 8,958 | 262 | 623,068 | 632,288 |

78 builds produced 44 distinct images. All 236 edits across the search
passed 109 distinct Lean checks after deduplication. The winning nine
edits saved 27 instruction bytes and reduced alignment by five bytes.
Rattle resolved all 573 OCM1 and 2,430 CompactSwitch code records.
OCM1 had no qualifying edits. Both finalists restored all bytes, and
the selected image did so again in a clean working directory.

| Stage | CPU seconds |
|---|---:|
| Literal, period and DEFLATE comparison | 0.652 |
| OCM1 and CompactSwitch fits | 133.873 |
| Compilation, linking and instruction search | 18.598 |
| Lean local checks and Rattle audits | 11.034 |
| Both finalist replays | 209.031 |
| Lean minimum check | 2.570 |
| Stages through certification | 375.758 |
| Independent winner replay | 149.947 |
| Total including independent replay | 525.705 |

The staged run replayed byte-identical finalists to those in the final
ledger, with overlapping work. The switch fit used the conservative
baseline allowance and completed without a cutoff. Wall and CPU times
per stage are recorded separately. Peak process RSS was 704,896 KiB.
Totals exclude one-time dependency installation and Rattle compilation,
development runs and the regression suite. The CLI times its own run
including a second execution of the winner.

## Linked x86-64 instruction search

This opt-in experiment extends the standalone builder. Keep the bounded
tiny64 enumerator separate so its old certificates retain their meaning.

```sh
python3 -m pip install -r requirements-x86.txt
python3 encoding.py --catalog > forms.jsonl
python3 encoding.py --hex 55
python3 standalone.py --x86 --lean --lift records original restore
./restore > recovered
cmp original recovered
python3 bench_machine.py /path/to/calgary > prices.json
python3 machine.py machine.json
```

### Coverage

[Encoding](encoding.py) represents every string of 1 through 15 bytes.
The key is the big-endian integer with an extra leading 01 byte, so
leading zeros, redundant prefixes and alternate encodings survive.
The key and instruction records exist only during analysis. The shipped
program contains the original encoding bytes. Arbitrary byte queries
are never executed. A supplied sequence can be truncated, contain
trailing bytes or have an unrecognized form. Representation by itself
makes no validity or CPU support claim.

The pinned iced-x86 table exposes 4,690 long-mode forms across legacy,
VEX, EVEX, XOP, 3DNow! and MVEX. The catalog describes forms, not every
possible operand combination. Single-instruction queries support default,
AMD, KNC and MPX decoder profiles. The optimizer uses the default profile.
Extensions absent from this table can still be stored as raw bytes.
A decoder may also interpret a newer encoding differently. This is
not an exhaustive validity oracle for every processor.

[Machine](machine.py) links trusted readers with code boundary symbols.
It lifts the instruction region including alignment NOPs, preserving
addresses, bytes, form, control-flow class, memory/register accesses
and flag masks. The linker keeps constants and packet bytes outside
that region. Each lift must serialize to the exact original code.
The optional new directory receives the original and chosen instruction
lists. Unknown instructions exclude a build from selection.

The optimizer tests 13 GCC profiles, two section orders and a guarded
assembly rewrite. AND with 255 on an eligible 32-bit register can become
MOVZX from its low byte when arithmetic flags are overwritten before use.
The scan stops at labels, branches, calls, flag reads and unfamiliar
instructions. The assembler and linker recompute branch displacements
and layout. Every model finalist must execute successfully and emit
exactly the input. A mismatch aborts publication. No selector, IR or
proof bytes are needed at runtime.

[Machine.lean](Machine.lean) covers recoverability of the raw representation,
lossless translation for any form classifier, a 16-register integer model,
memory, stack writes, arithmetic flags and the local rewrite under a
flag-independence hypothesis. IP is a logical label in this proof. It
assumes normal execution without faults or asynchronous observation.
The finite certificate requires a successful replay of a size minimum.
The price checker verifies all components and the measured minimum.
The formalization does not establish all instruction semantics, correctness
of the decoder, compiler, linker, flag scan or ELF loader. No unrestricted
x86 program optimality claim follows.

### Full Calgary measurement

[Receipt](machine.json) for the 3,141,622-byte manifest concatenation,
GCC 14.2, Linux x86-64. The initial readers matched the existing linked
executables byte for byte. All 76 layouts round-tripped with no opaque
instructions. There were 42 distinct ELFs. Each price includes headers,
code, constants, loaded alignment and all data. The stdout contract
does not encode a file directory.

| Reader | Instructions | Code | Other ELF | Payload | Total |
|---|---:|---:|---:|---:|---:|
| OCM1 original | 559 | 2,140 | 232 | 654,257 | 656,629 |
| OCM1 selected | 573 | 2,073 | 232 | 654,257 | 656,562 |
| CompactSwitch original | 2,446 | 9,006 | 262 | 623,068 | 632,336 |
| CompactSwitch selected | 2,432 | 8,990 | 262 | 623,068 | 632,320 |

OCM1 benefited from -Oz and -fno-tree-pre. CompactSwitch benefited
from -fno-tree-ter. Neither winner needed the AND rewrite. The same
payload can make a shorter program even with more instructions.

This was a staged run. The OCM1 fit includes the previous baseline
selection and original OCM1 replay. CompactSwitch used the previous
647,360-byte payload allowance and completed without a cutoff. Both
packets matched their prior versions. The CLI uses a looser bound for
new layouts. CPU seconds include cold compiles and link searches.
Stages ran concurrently, so their wall times are not additive.

| Stage | Fit CPU | Search CPU | Finalist replay CPU |
|---|---:|---:|---:|
| OCM1 | 46.70 | 4.35 | 24.94 |
| CompactSwitch | 105.71 | 11.78 | 132.28 |

Total measured stage CPU was 325.76 seconds. A separate empty-directory
replay verified the complete output again in 132.08 CPU seconds
(132.85 wall). Peak process RSS was 704,896 KiB.
These figures exclude development trials, proof checking and the test
suite. They are measurements of the recorded stages, not a single timed
invocation of the new command.

## Automatic OCM1 and CompactSwitch selection

Run from this folder on Linux x86-64 with GCC, G++, binutils, zlib
development headers and Python 3.11+. No prior MinArc build is needed.

```sh
python3 standalone.py original restore
./restore > recovered
cmp original recovered
python3 bench_switch.py /path/to/calgary > measurements.jsonl
python3 bench_switch.py --verify measurements.jsonl
python3 audit_switch.py /path/to/calgary > unbounded.jsonl
python3 bench_switch.py --verify measurements.jsonl --audit unbounded.jsonl
lean -DwarningAsError=true Switch.lean
```

The default starts with the cheapest literal, repeating pattern or
DEFLATE executable. For nonempty inputs through 64 MiB, it challenges
that program with OCM1 and then CompactSwitch. Ties retain the incumbent.
Only the winning ELF ships. Selection adds zero bytes. The tool executes
each new model winner before accepting it. Use `--ocm1` to stop after
the online model, `--fast` to skip both models, `--raw` to wrap an existing
raw stream, or `--minarc` for the separate full SFX search below.
General and tiny64 keep their own menus.

### When switching pays

On full Calgary the CompactSwitch reader costs 9,268 bytes and the OCM1
reader costs 2,372. CompactSwitch must save **at least 6,897 payload bytes**
to win. It also has to beat any smaller baseline. Both reader lengths are
measured at build time with the input length compiled in. The 16 KiB random control gave a 9,284-byte switch reader. The switch
probe uses the same linker script, a final packet and disabled linker
relaxation. The winning packet is relinked because its end address matters.
The final length and packet tail are checked before acceptance.

For n positive bytes the minimum packet costs

```text
11 + ceil(n / 32768) + ceil((33 + 3 * ceil(n / 16384)) / 8)
```

Ten fitted bytes and one width ID accompany the guidance. Each block
needs two closing bits and at least one tag bit, with one extra bit
for the first tag and 32 bits of final lookahead. With these reader
sizes even the 17-byte minimum cannot beat literal through 9,044 input
bytes. If the minimum cannot win, fitting is skipped.

Otherwise [switch_bound.cpp](switch_bound.cpp) uses the native encoder.
After fitting, every 4,096 bytes and at the end of the switching pass,
each block contributes the least emitted plus pending bits across its
four forecasts. Partial blocks count and future blocks contribute zero
before framing. Emission settles pending bits and renormalization cannot
decrease that total. The encoder stops only if **all five widths** are
too expensive, even with minimum tags and closing costs. Survivors
run the original dynamic program and pay the actual rounded packet size.
The JSON field `switch_floor` is a lower bound on early exits and an
exact payload price on completion. The original native tool is unchanged
when compiled without the progress hook.

[Switch.lean](Switch.lean) proves minimum selection, tie behavior,
conditional exactness, the crossover and the price bounds for all widths.
The receipt check evaluates the numeric comparisons in Lean. It assumes
the measured sizes and prefix bounds. Executable correctness and the C++
implementation are tested empirically. This search certifies no global
minimum over arbitrary x86 programs.

### Calgary results

All 14 files were checked against the repository SHA-256 manifest. The
solid target is the 3,141,622-byte concatenation in manifest order.
This contract restores stdout only. It carries no file directory, names
or per-file checksums. Each individual result pays for a separate ELF.

| Input | OCM1 ELF | CompactSwitch ELF | Winner |
|---|---:|---:|---|
| book1 | 201,862 | 206,997 | OCM1 |
| book2 | 130,066 | 135,037 | OCM1 |
| book1 followed by book2 | 326,763 | 329,450 | OCM1 |
| pic | 44,330 | 32,932 | CompactSwitch |
| Full Calgary solid | 656,629 | 632,336 | CompactSwitch |

OCM1 won 13 of the 14 separate files. Choosing per file cost 689,249
bytes, down from 700,647 for OCM1 alone and 768,781 for CompactSwitch alone. File size is a poor proxy.
The combined books still favor OCM1 while the smaller pic favors switching.

For solid Calgary, the OCM1 payload was 654,257 bytes. CompactSwitch
could spend at most 647,360 bytes and spent 623,068. The 16,384-byte
grid used 192 blocks, 261 tag bits, 384 close bits and 4,983,009
renormalization bits. Adding 32 lookahead bits and two padding bits
gives 622,961 bytes, plus 10 fitted bytes, 96 guidance bytes and one
width byte. With ELF headers, code, constants and alignment included,
the net saving was 24,293 bytes (3.70%). The literal and DEFLATE
alternatives cost 3,141,863 and 1,022,532 bytes.

Selection and verification took 421.11 CPU seconds (482.28 wall).
The independent replay took 187.49 CPU seconds (198.85 wall), versus
23.96 CPU seconds for the earlier OCM1 replay. Peak process RSS
was 705,024 KiB. Selection optimizes bytes. Use `--ocm1` to trade
some compression for faster decoding.

[Selection receipts](switch.jsonl) include the cold build, both model
fits when eligible, verification of model winners and a separately
timed replay after removing the source. Memory is the cumulative
per-process high-water mark in KiB. Independent cases ran concurrently
with one model thread per case. Timing varies with machine load.
[Unbounded controls](unbounded.jsonl) price the complete switch programs
even when the default stops early. These diagnostic runs are separate
from selection. The smaller controls reuse one compiled native encoder.
For solid Calgary the unrestricted fit produced a byte-identical packet
and the linked program matched the previously verified executable by
direct comparison. The selector itself carries no audit data.

## OCM1 stage

```sh
python3 bench_auto.py /path/to/calgary
lean -DwarningAsError=true Automatic.lean
```

### Break-even rule

Let B be the smallest previous ELF and R the measured OCM1 reader
including framing. A strict win permits at most B − R − 1 payload bytes.
A tie keeps the prior program. On GCC 14.2 here, R was 2,372 versus
1,787 for DEFLATE. OCM1 therefore needs at least 586 fewer payload bytes
to beat DEFLATE, and may still lose to literal or period. The minimum
OCM1 payload is five bytes. With the 241-byte literal reader in this
build, no input of 2,136 bytes or less can win with OCM1. These sizes
are measured per build. There is no assumed crossover by file size alone.

The builder links the original fixed-length OCM1 reader with reserved
packet space. It measures the prefix, replaces the placeholder with the
winning payload, and shrinks the first ELF load segment to the actual
size. Virtual addresses stay fixed. There is no extra selector byte.
An OCM1 winner must execute and reproduce the complete source before
it can be saved. Toolchain failures and replay mismatches are errors.

The previous menu is priced first. If its size rules out even a five-byte
OCM1 payload the model is skipped. Otherwise [bounded.cpp](bounded.cpp)
uses the existing forward model and range coder. After each decision:

```text
minimum final payload bytes = ceil((emitted bits + pending bits + 34) / 8)
```

Emitting a bit settles all pending complements. An underflow defers one
more. Neither can decrease their sum. Finish adds one pending bit, emits
a bit plus all pending complements and appends 32 zero bits. The encoder
can quit as soon as the rounded bound exceeds the allowance. Winning
streams always need a complete fit. [Automatic.lean](Automatic.lean)
checks these arithmetic rules under the stated coder semantics, not the
C++ implementation or ELF loader. Tests compare cutoff and full streams
with the original OCM1 encoder. Exact cutoff requires some work and does
not predict every winner from an input sample.

### OCM1 stage measurements

[Receipts](auto.jsonl) include compiler, input hashes, per-process peak
memory and CPU and wall seconds. Each selected ELF recovered exactly.
Build CPU includes compiler startup and the OCM1 winner replay. Timings
are single runs. Memory figures are cumulative process high-water marks.

| Input | Previous ELF | OCM1 stage ELF | Decision |
|---|---:|---:|---|
| AB repeated 16 times | 273 | 273 | Reader floor, literal |
| Random 4 KiB | 4,337 | 4,337 | Prefix floor, literal |
| Repeated 2 KiB block, 16 KiB | 4,004 | 4,004 | Prefix floor, DEFLATE |
| Mixed 24,800 bytes | 4,230 | 4,230 | Prefix floor, DEFLATE |
| First 32 KiB of book1 | 16,254 | 13,362 | OCM1 |
| Calgary solid | 1,022,532 | 656,629 | OCM1 |

The mixed case stopped after 14,820 of 198,400 binary decisions. Calgary
used 47.80 CPU seconds to build and verify, then 23.96 to recover
independently. The measured 654,257-byte payload matched the original
OCM1 candidate byte for byte. The Calgary target is one concatenated
stream without a directory.

## Bounded instruction search

Run here with Python 3.11+ and the repository Lean toolchain.

```sh
python3 -c 'open("ramp.bin","xb").write(bytes(range(32)))'
python3 search.py ramp.bin --save ramp.x86
python3 search.py ramp.bin --champion ramp.x86
python3 -m unittest -v
lean -DwarningAsError=true Bounds.lean
```

The first search tries 69,431 candidates. The winner is
`aa fe c0 e2 fb c3` (STOSB, INC AL, LOOP back five bytes, RET).
It takes 97 modeled steps. The second search validates the incumbent
and checks only lengths 1 through 5, covering 68,903 shorter programs.
The proved-by-enumeration minimum is six bytes **in tiny64-v1**.
The literal baseline takes 35. The raw DEFLATE comparison depends on zlib.

## Machine contract

The format is a raw function body with a fixed calling convention.
The runner knows n, the required output length. AL starts at zero, RCX
at n, RDI at the output buffer, RSI at byte offset 3 in the program and
DF clear. The output buffer is disjoint from code and stack. RET signals
completion. Require exactly n stores in order, no overflow and exact
output equality. No other inputs, system calls or writable code.
The interpreter reads bytes as data. Never run a candidate natively.

The finite grammar admits exactly two alternatives.

* A sequence of zero or more instructions followed by C3 (RET).
  Instructions are AA (STOSB), B0 imm8 (MOV AL), FE C0 or FE C8
  (INC or DEC AL), and E2 rel8 (LOOP). Branches must target the start
  of a prior instruction or the LOOP itself. LOOP decrements RCX modulo
  2^64 and jumps for nonzero RCX. AL wraps modulo 256.
* F3 A4 C3 (REP MOVSB then RET) followed by n literal bytes. The
  target fixes the only successful literal, hence no other literal
  candidates need testing.

All bytes of the selected body count, including data and RET. A shared
runner supplies the output length and calling convention. This is a
conditional description length. It excludes an ELF loader, standalone
decoder, directory, checksums and any packaging. A Calgary ZPAQ file,
General archive or raw DEFLATE stream cannot become an incumbent simply
by supplying its byte count. A candidate must replay under this contract.

## Three bounds

1. Program size controls how many strings exist. The literal always
   gives an upper bound of n+3. A verified shorter champion replaces
   it. Only strict improvements are searched. Optional --ceiling K
   further limits lengths tested, inclusively. It cannot lower the
   reported upper bound without an actual witness.
2. Execution fuel controls when each trial ends. Every instruction
   consumes one step and REP consumes one additional step per byte.
   Default max(64,3n+2), minimum n+2 to preserve the literal fallback.
   This is neither hardware cycles nor an unrestricted halting test.
3. Search effort controls how much work to attempt now. --trials
   defaults to 100000 full candidates. A partial length stays open.
   A closed interval means optimal within this grammar and fuel.
   Increasing fuel can admit a new shorter winner, so start lower-bound
   accounting over whenever the machine contract changes.

Bounds.lean proves the general length-layer, incumbent and fuel rules.
Coverage of the x86 grammar and interpreter correctness are tested in
Python and are outside the Lean proof. Enumeration grows exponentially.
Use tiny inputs. Large inputs are suitable only for testing bounds or
individual witnesses. The code is original under MinArc's MIT license.

## Standalone DEFLATE baseline

The second experiment compares complete Linux x86-64 executables.
It does not add a free decompression instruction to tiny64-v1.
The search is over compiled templates, separate from exhaustive tiny64
search. Source files here are original MIT code following
[RFC 1951](https://www.rfc-editor.org/rfc/rfc1951).

```sh
python3 standalone.py --fast original restore
./restore > recovered
cmp original recovered
# Or embed an existing single raw DEFLATE stream, without recompressing it.
python3 standalone.py --raw stream.deflate inflate
./inflate > out
```

Build on Linux x86-64 with Python 3.11+, GCC supporting -Oz, GNU ld and
objcopy. Ordinary compression uses Python zlib level 9, one stream and
no preset dictionary. The generated ELF only needs the Linux kernel.
The entry point writes bytes to stdout and exits. Output names and file
boundaries are external. The raw mode expects exactly one stream with
no zlib/gzip container or trailing bytes. Invalid streams may produce a
partial output before the reader exits with an error. Raw DEFLATE has no
checksum. Use trusted inputs and check the result, since output size is
not capped by the reader.

The compiler produces a fixed freestanding decoder. The builder packages
its machine code, constant tables and input together. Stored blocks,
canonical fixed and dynamic Huffman codes, bit extraction, overlaps and
the rolling 32 KiB history are implemented in inflate.c. The program
does not need the source, a loader library, zlib or an input file.
The only syscalls are write and exit. The builder compares the literal
writer and DEFLATE executable, plus a repeating seed of up to 256 bytes
when applicable. The smallest complete executable wins. The literal
wins ties. The raw option bypasses selection. As with any executable,
only run files built from trusted code.

### Verification and measurement

```sh
python3 -m unittest
build=$(mktemp -d)
lean -o "$build/Bounds.olean" Bounds.lean
LEAN_PATH="$build" lean -DwarningAsError=true Standalone.lean
python3 bench_deflate.py /path/to/calgary
```

Standalone.lean proves the price ceiling for this selector assuming
correct candidates. The machine code is tested empirically. Tests include
the maximum distance and match length, an empty distance alphabet,
multiple blocks, repeated copies, invalid and truncated input.
The proof does not cover ELF execution or all possible compressed streams.

[Measurements](deflate.jsonl) record 20 inputs. Each selected executable
and each forced DEFLATE executable ran in an empty working directory
apart from the executable, with an empty environment, and recovered the
input exactly. The first five cases are development examples. The 14
manifest-verified Calgary files and their concatenation are comparisons.
Treat the solid run separately from individual runs.

| Input | Raw DEFLATE | DEFLATE ELF | Selected ELF |
|---|---:|---:|---:|
| Counting 0 to 31 | 34 | 1,821 | 273 |
| AB repeated 16 times | 6 | 1,793 | 273 |
| hello world plus newline, 32 times | 19 | 1,806 | 346 |
| Calgary concatenated | 1,020,745 | 1,022,532 | 1,022,532 |

The measured GCC 14 build costs 176 ELF bytes, 1,603 decoder and table
bytes and 8 bytes of stream length. The 14 separate executables total
1,042,769 bytes. The solid input is one 3,141,622-byte string in manifest
order. It has no directory and does not qualify as a Calgary submission.

The one-time build of all three templates took 0.201 CPU seconds.
Selection and encoding for the solid run used 0.393 CPU seconds and
recovery used 0.077 CPU seconds. The harness measures encoding in memory
including zlib replay, then times execution and output capture separately.
Peak memory fields are cumulative process high-water marks through each
stage, not incremental allocation. Timing and code sizes vary by system.

## Include MinArc in the executable search

Build from the repository root with GCC, G++, binutils, static libc and
zlib development libraries installed. Add the pinned Lean toolchain to
PATH if using the optional price check.

```sh
bash core/build.sh
cd research/shortest_x86
OMP_NUM_THREADS=1 python3 standalone.py original winner --minarc --lean
./winner > recovered
cmp original recovered
python3 -m unittest
python3 bench_minarc.py /path/to/calgary
```

The --raw mode wraps existing streams. The --fast mode preserves the previous menu. The new mode compares the
existing literal, period and raw DEFLATE executables with the applicable
[MinArc SFX](../../optimization/sfx.py) menu. The SFX builder includes
its own literal, shortest-period, LZ and context models plus OCM1 and
the native and compact switching routes where eligible. The latter can
require significant memory and minutes per run. The mode is opt-in.
Use single-stream inputs of at most 1 GiB. As for MinArc SFX, the
expensive outcome models apply from 1 MiB through 64 MiB.

The previous winner and every improving SFX candidate must replay
exactly. Once a verified SFX incumbent exists, the new mode can skip
execution of an equal or larger ELF after measuring its actual size.
Such rows carry skipped_at_bytes instead of a decode time. The normal
minarc.py sfx command still verifies every image. A failed build or
mismatch stops selection. The incumbent survives ties. The
selected ELF is copied verbatim without adding a wrapper, menu, decoder
library or metadata. Run it with no arguments to recover the byte stream
on standard output. Its program and payload together determine the output
length. This is a separate objective from the conditional tiny64 search.
The score does not cover a folder directory or the cost of distributing
the encoder. No externally supplied executables are run by the builder.

The optional Lean check runs the existing SFX menu checker plus the
[comparison proof](Compare.lean) on the two measured price lists. The
proof concerns prices supplied by the builder. Compiler correctness,
coverage of the measured templates and byte recovery remain empirical.
A win over every offered program does not establish a minimum over
arbitrary x86-64 machine code.

### Measured tradeoffs

[Receipts](minarc.jsonl) give the input hashes, complete executable sizes,
reader and payload costs, and replay times. The five smaller development
cases use the combined builder directly. The separate Calgary experiment
uses the same manifest order and SHA-256 as bench_deflate.py.

| Input | Previous winner | With MinArc | Selected program |
|---|---:|---:|---|
| Ramp, 32 bytes | 273 | 263 | Literal |
| Repeating AB, 32 bytes | 273 | 263 | Literal |
| Repeating greeting, 384 bytes | 346 | 339 | Period |
| Noise, 64 bytes | 305 | 295 | Literal |
| Mixed, 24,800 bytes | 4,230 | 2,800 | Delta order 2 |
| Calgary, 3,141,622 bytes | 1,022,532 | 632,336 | Compact switching |

| Calgary program | Payload | Reader and framing | Total | Decode CPU seconds |
|---|---:|---:|---:|---:|
| DEFLATE | 1,020,745 | 1,787 | 1,022,532 | 0.203 |
| OCM1 | 654,257 | 2,372 | 656,629 | 33.305 |
| Compact switching | 623,068 | 9,268 | 632,336 | 197.141 |

Smaller reader size explains the literal and period wins. On Calgary,
the compact reader costs 7,481 more bytes than the DEFLATE reader, but
the payload saves 397,677. Selecting by payload alone would miss the
substantial reader cost of the statically linked native routes.

The Calgary comparison ran in stages with one thread per fit and
overlapping jobs. It used the same SFX candidate constructors and
selection and Lean checks as --minarc. To overlap fitting and decoding,
the three native packet inputs came from an earlier run. A fresh OCM4
fit regenerated all three byte for byte. The compact packet was also
checked against the fresh OCSW transformation. All 16 SFX images were
built and measured. Fourteen replayed exactly. The statically linked
OC5A and OCSW images each cost 2,051,168 bytes, exceeding the verified
656,629-byte incumbent. Their initial executions were interrupted and
received no correctness credit. Their measured sizes suffice to exclude
them. A failed replay of a contender is never counted as success.

Successful stages used 546.56 CPU seconds including builds, model fitting,
baseline generation and candidate replays. This excludes interrupted
attempts, separate Lean checking and building the shared encoder tools.
The Calgary receipt lists per-stage wall seconds, CPU seconds and process
peak KiB in that order. Wall times overlap. Single-run timings depend on
host load. bench_minarc.py reproduces the comparison serially with size
pruning, so it may skip more dominated images and use less CPU.

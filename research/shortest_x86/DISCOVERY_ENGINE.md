# Predictor discovery and raw x86-64 search

The shortest file in this experiment is **572,972 bytes**, down 10 bytes
from [the prior unified search](UNIFIED.md). This is the minimum of the
measured price table. Arbitrary Linux x86-64 programs remain open. The
[receipt](round18.json) separates the two search spaces, arithmetic
boundaries, measurements and replay evidence.

## What the optimizer found

The teacher predicts 18,022,496 binary decisions. The new mixer takes the
integer logarithm of one plus the minority probability level. It separates
the resulting buckets by whether the current file index is at least ten.
Both values are available during decoding. The selected calibration then
adds one to minority levels 4 through 7 and restores the original polarity.
The teacher learns from the decoded bit and its original probability, so
the final calibration can be screened on frozen predictions.

| Complete file | Arithmetic bytes | Packed decoder and seismic headers | All bytes |
|---|---:|---:|---:|
| Prior winner | 497,190 | 12,940 | 572,982 |
| Logarithmic buckets | 497,155 | 12,973 | 572,980 |
| File split | 497,155 | 12,966 | 572,973 |
| File split and calibration | 497,152 | 12,968 | **572,972** |
| File split and previous error gate | 497,134 | 13,001 | 572,987 |

The other 62,852 bytes are 232 ELF and program header bytes, 707 bytes
of instructions, 50 bytes of constants and name, 105 mask digits,
37,781 seismic bytes, 5,702 side bytes and 18,275 picture bytes. The
4,800 seismic header bytes are already inside the packed component.
The output has no external weights, trace, selector or dictionary file.

1. Four confidence partitions cross with three feature representations.
   All 12 train for 1,048,576 bits. The baseline and the best alternative
   retrain from zero on all decisions. The file split tied the baseline
   on the sample. Ten other hypotheses have no full-file price.
2. On each of three full traces, score 9,216 gates by histogram log loss.
   Re-encode and independently read back one leader in each of four
   groups plus the control. This screens 27,648 proposals. No lower bound
   is inferred from their ranking.
3. Build 15 packet and decoder pairs. Keep the earlier incumbent too.
   Reassemble all 32 address choices and 90 register assignments for
   every new geometry. Their instruction widths match the previous vector
   element by element. The 43,200 new prices plus 2,880 retained prices
   yield 46,080 combinations. Two assignments use 707 bytes of
   instructions each. One minimizing layout is actually linked per new packet.
   Only the top two complete files receive fresh native replays.
4. The Lean check proves the minimum of the measured Cartesian product
   and the bucket, calibration and arithmetic lemmas. The measured widths,
   compiler output, emulator, CPU timings and long trace scans are external
   evidence. A passing receipt check does not discharge those assumptions.
5. The calibrated stream consumes 3,977,244 bits, including 28 fixed side
   bits. E3 renormalization puts the terminal interval across two adjacent
   3,977,212-bit prefixes. Both share 3,977,208 bits. For each prefix,
   497,148 four-byte mismatches and four partial mismatches rule out every
   earlier boundary. Last bytes 128 through 133 work. Full readbacks used
   both endpoints. This proves a conditional stream minimum with this
   forecast, termination convention and following side stream.

## Search without a predictor template

[ArbitrarySearch.lean](ArbitrarySearch.lean) gives a reference enumeration
of every byte string up to a length bound, including embedded data, with a
minimum theorem parameterized by a total interpreter. For a fixed
deterministic machine with a complete finite list of states, it also proves
that reachability within the state count is equivalent to eventual
reachability. The state includes everything that influences future output.
The count is impractically large for a real computer. A separate diagonal
argument states the compilation hypothesis needed for the idealized
unbounded universal-language obstruction.

Three executable profiles address different parts of the search.

* **Static ELF** considers every shorter length by a necessary format
  filter. Overlapping program headers are allowed. A 68-byte example
  meets the structural checks and is never run. Lean and independent Z3
  checks exclude shorter headers. For each length from 68 through
  572,971, fewer than 2^-145 of the byte strings survive even the
  fixed-field projection. All those lengths remain open. This contract
  assumes 4 KiB pages, static entry on an executable file page, a complete
  program table, no interpreter and the identification fields in
  [elf_frontier.py](elf_frontier.py). There is no conclusion about other
  Linux loading conventions.
* **Raw return** ranks and resumes arbitrary bytes under a fixed ABI
  with unprefixed C3 as the success sentinel, immutable code and sequential
  output. Unknown operations remain open. The strict two-byte audit uses
  iced-x86 write metadata. For output 01, 91 AA C3 is optimal in this
  profile. Other descriptions of the same length can remain open without
  affecting the minimum.
* **Fallthrough** needs no sentinel. Reaching the exact end with the
  required output succeeds. All 65,793 bodies of length zero through two
  are excluded for Calgary. The minimum for 01 is 91 AA since RCX starts
  at target length. These byte counts exclude the virtual runner.
  [The model](fallthrough.py) specifies scalar operations, direct
  branches including overlapping instruction starts, private stack,
  append-only output and repeated fills or copies from immutable code.
  Operations outside this model trap. Backend disagreement stays open.
  With `--until-repeat`, Brent cycle detection compares full guest GPRs,
  PC, flags, undefined flag mask, stack and matched output position.
  That position determines the output contents. Exhausting a step budget
  in this mode leaves the candidate open.

### Pruning whole lengths before execution

For k at least 9, count distinct target windows of k bytes that lack
period four. A scalar write of at most eight bytes cannot contain one.
A repeated byte or dword fill cannot contain one either. A copied window
must already occur in the code. At most k−1 windows straddle each join.
For n code bytes and f positive steps, the necessary inequality is

```math
D_k \leq \max(0,n-k+1)+(f-1)(k-1).
```

[WindowBound.lean](WindowBound.lean) proves this from block semantics.
The C++ counter sorts exact byte prefixes, without hashing. For Calgary,
D₁₁ is 1,975,826. At most 572,961 of those windows fit in a program of
572,971 bytes. At 140,287 steps the necessary length is 572,976. At
140,288 steps the bound drops to 572,966 and leaves shorter candidates
unresolved. Each REP counts as one macro step. A step is neither a CPU
cycle nor a native Linux runtime estimate.

For a separate trace model, an arbitrary memory overwrite creates two
joins. A computed W-byte replacement can introduce at most
max(0,W+1−k) internal windows, and a substring of known memory adds
none internally. The history theorem charges every new source, join,
mapping and output event. With only the program and periodic zeros
initially available, the measured inventory requires at least 23,197
events if each can introduce a 64-byte computed word and two joins.
Additional free starting data reduces the bound. Operations exceeding an
event allowance require multiple charges. This is a necessary condition
for traces meeting that accounting contract, independent of their opcode
spelling.

## Reproduction

Run in the repository root on x86-64 Linux with Python 3.11 or newer,
GCC/G++, GNU binutils, Lean 4.19.0, and libz3.so.4. This run used Z3
4.13.3, iced-x86 1.22.0 and Unicorn 2.1.4. Rattle was unavailable.
Iced decodes the linked loader, Z3 checks 12 local equations per linked
file, and Unicorn reconstructs the inner image with virtual syscalls.
Those checks do not prove the entire x86 ISA or decoder. Only pinned
MinArc files may run natively. Raw search never executes guest bytes on
the host. Use private, empty work directories for builds.

```sh
python -m pip install -r research/shortest_x86/requirements-search.txt
python -m optimization.x86 audit-discovery
python -m optimization.x86 audit-discovery --image MinArc-Calgary-572972.run
python -m optimization.x86 replay-discovery MinArc-Calgary-572972.run calgary
python -m optimization.x86 elf-frontier MinArc-Calgary-572972.run
python -m optimization.x86 raw 01 --max-bytes 3 --fuel 4 --trials 75000 --strict
python -m optimization.x86 fallthrough 01 --seed 91aa --fuel 2 --until-repeat
python -m optimization.x86 bound-calgary calgary --max-bytes 572971 --fuel 140287
python -m optimization.x86 bound-file target.bin --max-bytes 64 --fuel 100
```

The first command below reconstructs the cache from the existing
[round 15](INLINE.md) work directory and [round 17](UNIFIED.md) executable.
Keep the original signals and levels available. The second command
checks hashes, trains, screens, measures the full menu, runs Lean and
replays the two leading builds. The reference trace may also be supplied
directly from round 12. The original contest sources and Calgary files
are inputs to the earlier stages. They are not bundled here.

```sh
python -m optimization.x86 prepare-discovery ROUND15 MinArc-Calgary-572982.run CACHE
python -m optimization.x86 discover CACHE CACHE/baseline/forecast calgary OUT
python -m optimization.x86 audit-discovery OUT/round18.json --image OUT/winner.run
```

## Benchmark accounting

The native output is the concatenation specified by
[the Calgary manifest](../calgary.sha256). The replay reads all 14
originals, verifies each digest, and compares the complete 3,141,622 bytes
against stdout. The program runs alone in a temporary working directory
with an empty environment and standard input closed to external data.
The directory is checked again for additional files. The kernel and CPU
are part of the Linux execution convention.

| Stage on existing traces | CPU seconds |
|---|---:|
| 12 sample predictors and feature encodings | 42.040 |
| Full training and stream checks | 30.999 |
| Original trace gate search | 8.054 |
| First seven links, packing and local SMT checks | 33.016 |
| Two additional gate searches and eight links | 75.017 |
| Reassemble all new loader prices | 132.711 |
| Raw examples and static ELF filter | 9.731 |
| Exact window inventory and bounds | 16.470 |
| Independent boundary scan, arithmetic replays and lemma check | 24.058 |
| Winner loader emulation | 56.115 |
| Collect and validate components | 0.408 |
| Eight Lean modules including generated certificate | 148.117 |
| **Warm search and checks** | **576.737** |

Stage times include subprocess user and system time. Concurrent builds
use the enclosing stage totals once. Per-row timings may overlap.
Generating a fresh compatible cache from existing round 15 and 17 products
was checked separately and used another 91.121 CPU seconds. This includes
re-extracting the prior inner image and regenerating the baseline forecast.
It excludes earlier research. Historical teacher build and capture used
10.287 and 1,721.868 CPU seconds. The round 15 PPM/control stage used
365.747 CPU seconds. See [the earlier benchmark](INLINE.md) for scope.
Development, repeated audits, regression tests and earlier optimization
rounds are separate from the benchmark. No timing reduction is inferred
from executable size.

The native winning process used 3,741.248 user and 58.292 system seconds
(3,799.540 CPU seconds), 5,044.146 elapsed seconds in a shared environment
and 757,656 KiB peak RSS. With the verification harness, its run used
3,800.425 CPU seconds. Search plus this replay used **4,377.161 CPU
seconds** on the warm cache. These are measured durations on this host.
The step bounds use separate units.

* Winning ELF SHA-256 `6d4ca8e24ff99de44e0da165a4c12fc08e08614d41402b0ce8d785b3f947f421`
* Reconstructed SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`

The 572,973-byte runner-up also passed a full replay. It used 3,475.674
child CPU seconds, 4,366.291 wall seconds and 757,656 KiB peak RSS.
The successful retry including its diagnostic harness used 3,538.665 CPU
seconds. Search and both successful runs together used **7,915.826 CPU
seconds**. They ran under varying shared load. The first runner-up attempt
failed a combined validation assertion after at least 836.92 child CPU
seconds. The cause and exact total were not captured. The retry recorded
exit code zero, exact stdout, and only the original executable in the
directory. Including the failed attempt brings the measured benchmark
work to **at least 8,752.746 CPU seconds**, before the separate cache
rebuild and development checks. The supplemental receipt also records
162.441 CPU seconds for an earlier audit and 26.281 for an instrumented
prefix check matching 131,072 native predictions.

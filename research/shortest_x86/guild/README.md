# Guild discovery in the Calgary optimizer

This experiment holds the suffix teacher, arithmetic coder, seismic, side
and picture streams fixed. Encoder and reader use the same causal feature
of the seven-bank mixer. The ELF needs no trace or fitted table.

## Search

1. Screen five distributed windows of 65,536 bit observations from the
   pinned trace with cold state. These are training samples on Calgary.
2. Synthesize identity, Gray and fold histories. Normalize two Gray passes
   to fold and cancel inverse pairs. Compare copying the previous byte with
   two-tap extrapolation in each mapped domain. Invert before voting. The
   mapped copy and its error-equality test reduce to the raw copy by
   injectivity. Check all six variants in the screen.
3. Add a signed vote to feature 17. A prefix disagreement divides its weight
   by eight. A hit on the previous prediction quadruples it. The mixer
   learns online. These taps are integer specializations (1,0) and (2,-1)
   on transformed bytes. The separate SFX route fits Q28 word coefficients.
4. Rank by mean excess loss over the per-window minimum plus one tariff bit
   per tap and eight for Gray or four for fold. Price the two leading
   challengers and the control. Calibrate remaining projections with observed
   two-tap forecast error and packed overhead. Extrapolate extra reader and
   CPU cost from the second tap with a floor of zero. One CPU minute counts
   as one byte in the queue only. Build both remaining maps in that order.
5. Regenerate all 18,022,496 decisions per model, check the arithmetic stream
   and 8,064 implicit bits, then price both layouts on all 14 files. The
   control reproduces the pinned suffix ELF. No outer selector is required.

[GuildDiscovery.lean](../../../proofs/GuildDiscovery.lean) models coverage,
nested prices, equivalent maps, causal synchronization and learning updates.
The tests compare generated C++ votes against an independent inverse-table
calculation for all 255 possible sentinel prefixes. The cost model uses
floating point and empirical timings. Lean checks the recorded price minimum.
The scope excludes compiler correctness and unrestricted program optimality.

## Reproduction

Use Linux x86-64, GCC 14.2, Python 3.12 and Lean 4.19. From the repository
root use the [suffix inputs](../suffix/README.md) including the PR 99 seed,
original files and pinned signals. Use fresh private work directories.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" guild audit
python3 "$cli" guild bench WORK SEED CALGARY SIGNALS
python3 "$cli" guild native NATIVE_WORK SEED CALGARY SIGNALS
bash core/build.sh
OMP_NUM_THREADS=1 python3 -m research.shortest_x86.guild.standalone SFX_WORK CALGARY
python3 -m unittest research.shortest_x86.guild.test_search
bash proofs/check-v1.sh
```

Native replay executes only the pinned winner in an empty directory with
an empty environment and no input. Sum the two inclusive batch totals and
verification, including parent and waited-child CPU. Setup, screening and
pair subtotals are nested. Child peak RSS is a high-water mark. Jobs overlap
in wall time. Prior seed and cache creation, repository build, tests,
proofs and CI are separate. Standard SFX timings include its own Lean checks
and a second source-free replay.

## Full Calgary results

The [first batch](report.json) and [learned queue](feedback.json) charge all
bytes of both ELFs for each model. The entries below show the smaller layout.

| Forecast | Main | Packed reader | Other | ELF | Change |
|---|---:|---:|---:|---:|---:|
| two-strong | 495559 | 13270 | 61369 | 570198 | 0 |
| raw copy | 495564 | 13342 | 61369 | 570275 | +77 |
| raw extrapolation | 495559 | 13362 | 61369 | 570290 | +92 |
| fold extrapolation | 495562 | 13385 | 61369 | 570316 | +118 |
| Gray extrapolation | 495562 | 13387 | 61369 | 570318 | +120 |

The constant 61,369 bytes include 1,080 loader, 37,467 net seismic,
4,573 side and 18,249 net picture bytes. [Minimum.lean](Minimum.lean)
covers ten prices. Even the cheapest challenger required 72 additional
reader bytes. The learned queue ordered the two mapped builds correctly
but overestimated both losses. The CPU estimate was identical for both.
This is insufficient evidence of predictive accuracy on other inputs.

The control rebuilt byte for byte. A [fresh standalone run](native.json)
of that exact image yielded all 3,141,622 bytes in manifest order. The
other images received stream and loader checks. First and second batch CPU
were 466.261 and 344.165 seconds including the 15.253-second screen.
Standalone verification took 1,193.961 CPU seconds and 1,285.419 wall seconds
with 758,004 KiB peak child RSS. Total specialist CPU was 2,004.386 seconds.

### Archive and SFX controls

General with --guild retained 621,806 bytes including 48 header and 40 frame
bytes. It took 516.539 CPU seconds to encode and 119.558 to decode, with
exact byte comparison. Repricing all 37 normalized offers took another
8.891 CPU seconds. The cheapest was plain zlib at 1,027,515 bytes including
framing. [Archive.lean](Archive.lean) compares the incumbent and these 37
offers. This shared-reader format excludes installed decoder code.

To reproduce the archive receipt, concatenate the files in manifest order
into RAW. Set OMP_NUM_THREADS=1 and use an empty folder A.

```sh
export OMP_NUM_THREADS=1
python3 minarc.py compress RAW A/arc --guild > A/encode.json
python3 minarc.py decompress A/arc A/out > A/decode.json
cmp RAW A/out
python3 -m research.shortest_x86.guild.archive CALGARY A
```

For the [columns](lanes.json) and [wave](waves.json) regression cases,
prepend an 8 KiB zero block. Preserving just the original nomination per
route gives 8,995 and 12,664 bytes. Distributed proposals select 1,391
(497 reader + 894 payload) and 2,289 (776 + 1,513). Both ran without
source files. These diagnostic savings do not transfer to the Calgary
specialist. The raw input and ELF remain private.

For an independent full Calgary measurement of just the three transform
and six numerical families, use the following command.

```sh
OMP_NUM_THREADS=1 python3 -m research.shortest_x86.guild.standalone --guild-only DIRECT_WORK CALGARY
```

This mode checks all nine finalists against the original bytes and records
all compiled offers. It writes progress.json after each replay, then checks
the nested price table with Lean and writes direct.json. It excludes the
unrelated base readers. In our initial combined standard SFX run the image
process failed while the compact switch reader was being tested. The old
error message did not record a status or a signal. The process terminated
before the combined ledger was written, so its CPU time is unknown and no
combined standard SFX minimum is claimed. Subsequent errors identify the
reader and return code. The standalone specialist and archive runs above
were separate and completed successfully.

The [direct run](direct.json) priced 27 complete ELFs. Each of the nine
family finalists reproduced all 3,141,622 bytes with no input and an empty
environment. [Direct.lean](Direct.lean) checks the nine nested minima.
Inverse Gray followed by LZ won at 1,269,960 bytes including 466 reader
bytes. The numerical minimum was 1,640,943 bytes. The run used 890.019
CPU seconds including 7.366 seconds for replay,
with 1,071.347 wall seconds and 458,588 KiB peak child
RSS. This separate measurement does not establish a minimum over all
standard SFX readers.

Use `python3 -m optimization.x86 guild audit` for the specialist audit.

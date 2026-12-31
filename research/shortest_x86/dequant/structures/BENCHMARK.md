# Five predictors on full Calgary

**572,205 bytes** for 3,141,622 original bytes, or 1.457094 bits per byte.
The winning file saves **15 bytes** against the 572,220-byte line-break
checkpoint, 410 against the 572,615-byte shared-history control and 511
against the 572,716-byte starting point. The runner-up is
572,207 bytes. The winning rule uses one parity at mask
17,416 and the decoded prefix. Slot zero in the
shared loader's mask table takes mask 41,152.

The [method and reproduction instructions](README.md) describe the search.
[Lean checked the minimum](evidence/Portfolio.lean) over 193 distinct
physical executables. These cover 32 subsets in six configurations and
one unmodified line-break checkpoint. Slots 0, 64 and 192 preserve the
three controls at their original prices with no selector charge.
The shared-history and line-break checkpoints became available after the
search started. The first 128-file grid reached 572,599 bytes. Adding
the line-break model lowered this by another 394 bytes. The independent
line-break work already accounts for much of the gain from the original
control. Only the last 15 bytes improve on that checkpoint.

This is the heavyweight Linux x86-64 solid stdout task with a single
input corpus. The minimum is conditional on the measured sizes and this
finite set. It excludes discarded settings and all other programs. The
corpus influenced both fitting and scoring, so this is an in-sample result.

The [separate regime experiment](../../../regime/README.md) on main
reports 571,618 bytes, 587 fewer than this file. It changes the object
and line-break representations and uses a different loader. Its report
records a cached reconstruction and leaves standalone replay open. That
experiment is outside the 193-file grid. This result establishes no
repository-wide size record.

## What saved space

The [prefix screen](evidence/pilots.json) ran 16 encoders with readback
over 1,048,576 decisions. The [full streams](evidence/streams.json) each
cover 18,022,496 decisions. The [second readback](evidence/line_streams.json)
also tested the new line stream's lookahead bytes. The compact line
columns use the 5,242-byte line stream, respectively without and with
the single learned outer edit. Positive deltas indicate growth.

| Active predictors | Setting | Main stream | Compact line | With edit | Last vs 572,220 |
|---|---:|---:|---:|---:|---:|
| Control | — | 497,026 | 572,213 | 572,211 | −9 |
| Hankel states | 2 | 496,983 | 572,215 | 572,210 | −10 |
| Rank-one errors | 3 | 497,024 | 572,339 | 572,336 | +116 |
| Sparse Walsh | 1 | 497,009 | 572,207 | 572,205 | −15 |
| Tensor train | 3 | 497,053 | 572,552 | 572,550 | +330 |
| Complex amplitudes | 3 | 497,032 | 572,393 | 572,388 | +168 |
| Hankel + Walsh | — | 496,974 | 572,233 | 572,229 | +9 |
| Hankel + rank one + Walsh | — | 496,972 | 572,338 | 572,332 | +112 |
| All five | — | 497,016 | 572,731 | 572,727 | +507 |

On the line-break control, compacting the loader saves seven bytes
(slot 128). Adding Walsh saves 17 arithmetic bytes and costs 11 packed
bytes (slot 132). Changing the outer mask saves four packed bytes and
costs two mask bytes (slot 164). The total saving is 7 + 6 + 2 = 15.
The shortest stream, 496,972 bytes, uses Hankel, rank one and Walsh.
It occupies 572,332 bytes with the same final wrapper.

Each predictor has 96 matched comparisons holding the four other switches
and the configuration fixed. These counts describe the grid, with no
assumption of independent observations.

| Predictor added | Smaller files | Ties | Best change in bytes | Worst change in bytes |
|---|---:|---:|---:|---:|
| Hankel states | 46 | 0 | −35 | +37 |
| Rank-one errors | 0 | 0 | +67 | +126 |
| Sparse Walsh | 48 | 2 | −42 | +30 |
| Tensor train | 0 | 0 | +238 | +339 |
| Complex amplitudes | 0 | 0 | +73 | +184 |

## Complete physical byte ledger

| Component | Original | Shared | Line control | Winner | Change vs line |
|---|---:|---:|---:|---:|---:|
| ELF and three program headers | 232 | 232 | 232 | 232 | 0 |
| Outer loader instructions | 695 | 709 | 716 | 709 | −7 |
| Name and constants | 50 | 50 | 50 | 50 | 0 |
| Mask encodings and delimiters | 100 | 104 | 104 | 106 | +2 |
| Packed reader plus 4,800 seismic header bytes | 12,855 | 12,736 | 12,794 | 12,801 | +7 |
| Seismic samples | 37,781 | 37,781 | 37,781 | 37,781 | 0 |
| Main arithmetic stream | 497,026 | 497,026 | 497,026 | 497,009 | −17 |
| Side stream | 5,702 | 5,702 | 5,242 | 5,242 | 0 |
| Picture stream | 18,275 | 18,275 | 18,275 | 18,275 | 0 |
| **Total** | **572,716** | **572,615** | **572,220** | **572,205** | **−15** |

The line reader before packing grew from 24,744 to 24,808 bytes.
Its cost is already in the packed line. All model choices, padding,
framing, constants, arithmetic termination and decoder code are in
the file. No external dictionary, predictor weights, cache or decoder
are required at replay. The program emits a byte string. The benchmark
excludes file system metadata, build tools, source, receipts and proofs.

## Native reconstruction

Each listed program ran in an empty directory with an empty environment,
standard input from /dev/null and stdout captured through a pipe. Each
exited successfully and produced exactly 3,141,622 bytes with no trailing
bytes or extra files. The verifier compared the full bytes and all 14
file slices against the [manifest](evidence/search.json). Every stream
passed arithmetic readback with both side streams. Each of the 192 fresh
builds passed a diagnostic loader check. The [first 128](evidence/handoffs.json)
and [additional 65](evidence/line_handoffs.json) physical loaders all
handed off exactly the expected inner program. The table lists every
complete standalone run in this experiment.

| Slot | File bytes | User CPU s | System CPU s | CPU s | Wall s | Peak KiB |
|---:|---:|---:|---:|---:|---:|---:|
| [36](evidence/extra-36.json) | 572,697 | 2,198.766 | 31.290 | 2,230.056 | 3,320.459 | 757,656 |
| [64](evidence/extra-64.json) | 572,615 | 1,358.980 | 14.766 | 1,373.746 | 1,469.748 | 757,504 |
| [164](evidence/verified.json) | 572,205 | 1,083.814 | 10.836 | 1,094.651 | 1,282.977 | 757,656 |

| SHA-256 | Digest |
|---|---|
| Original | `49099546e4b8726823aa870ccfc70dee9e80137f6bfd7e0c1ecf38c78a3d4a2f` |
| Shared | `1f70139938a24aefd2c3edd36e392e9b505b223abe17147f248ebebd26476b13` |
| Line control | `dd49b16b955e472518053e28d5cc49b832bb0b8bdf0645bb8392259dad81946b` |
| Winning ELF | `05110a8278c310fe7baa33c2a4ae113c12849b21213bf4077450230c4e5ba34c` |
| Inner ELF | `171285f2213e6b77af5928aa1eef7b40eda09b01b48ac578fffd10b067ebe82a` |
| Arithmetic stream | `d1d21eb7801c5f261a86d9c2aee188cfdfdfbe1ec422850d0c5fdb42812dcd93` |
| Concatenated Calgary output | `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124` |

## CPU ledger

Phase meters count user and system time in the parent and its waited-for
children on a shared Intel Xeon Platinum 8573C host. The prefix used
3 workers, full traces 4, builds 2,
projections 2, transfers 2 and shared wrappers 2.
The line extension used 3 build workers and
2 readback workers. Each native decode used one thread. Elapsed times overlap, including
waiting for upstream outputs. The maximum reported RSS for a single
process in these phases was 757,656 KiB. This excludes
aggregate concurrent memory. Load varied during the runs, so elapsed
time differences are unsuitable for a speed comparison.

| Operation | User CPU s | System CPU s | CPU s | Wall s |
|---|---:|---:|---:|---:|
| Check inputs, fit Hankel rows and score parities | 4.784 | 2.189 | 6.973 | 6.874 |
| Relink control and recover original reader | 1.174 | 0.369 | 1.543 | 1.688 |
| Compile, encode and read back 16 pilot streams | 91.423 | 13.393 | 104.816 | 38.173 |
| Compile, encode and read back 32 full streams | 2,813.308 | 389.127 | 3,202.435 | 2,106.747 |
| Build, pack and check the original 32 files | 382.182 | 86.818 | 469.000 | 2,101.807 |
| Score 125 mask changes and build slot 32 | 176.341 | 36.056 | 212.397 | 304.614 |
| Transfer, relink and check 31 files | 108.797 | 37.161 | 145.957 | 1,441.877 |
| Pack, link and check both shared wrappers on all streams | 268.687 | 104.047 | 372.735 | 808.506 |
| Check the first 128 physical handoffs | 185.716 | 54.182 | 239.898 | 751.824 |
| Compile the new line reader, build 64 files, retain the control | 318.058 | 57.684 | 375.742 | 178.704 |
| Read back 32 streams with the new suffix | 791.740 | 43.735 | 835.475 | 634.342 |
| Check 65 further physical handoffs | 35.673 | 8.508 | 44.181 | 63.361 |
| Check prices, inspect physical files and select | 3.724 | 4.749 | 8.473 | 19.566 |
| Generate witnesses and run Lean | 55.077 | 11.034 | 66.111 | 109.103 |
| Winner replay and byte comparisons | 1,084.015 | 11.031 | 1,095.046 | 1,283.860 |
| Extra replay and comparison, slot 36 | 2,198.883 | 31.384 | 2,230.267 | 3,321.465 |
| Extra replay and comparison, slot 64 | 1,359.108 | 14.992 | 1,374.100 | 1,470.162 |

The [metered search](evidence/summary.json) took **6,085.736 CPU seconds**
before native replay and **7,180.783 CPU seconds** including the winner and
comparison, with cached traces. The search charges the discarded trials.
Additional successful control replays bring the benchmark to **10,785.150
CPU seconds**. Regenerating the 612,764,864 bytes of build-time traces
adds [a previously measured 1,736.337 CPU seconds](../stream/evidence/capture.json).
Thus a cold search plus winner would total 8,917.119 CPU seconds, or
12,521.486 with the additional runs. These are sums of measured CPU,
without another cold run. The objective minimizes file length, with no
conversion of CPU time to bytes.

The [independent CLI rebuild](evidence/rebuild.json) of the single winning
recipe used 86.066 CPU seconds and reproduced the exact binary.
[Regression and frozen proof checks](evidence/regression.json) consumed
961.282 additional CPU seconds. A development packing check used
2.561 CPU seconds. These checks bring the metered total including
successful controls to 11,835.059 seconds on the cached path.

A separate [forecast diagnostic](cached_check.py) used 279.018 CPU
seconds across the [winner](evidence/cached-164.json) and the
[line control](evidence/cached-192.json). Both reproduced all bytes
using cached forecasts. They are outside the standalone timings.

The [attempt ledger](evidence/attempts.json) includes 4,685.444 additional
CPU seconds for the initial core checks, the first grid's selection and proof and four interrupted
replays, twice on slot 100 and once each on slots 164 and 192. Two other attempts stopped during memory pressure after
at least 680.78 and 374.85 CPU seconds for slots 0 and 4 respectively.
These are the last progress samples. The total including all recorded
work is **at least 17,855.151 CPU seconds** with the cache. Interrupted
attempts furnish no reconstruction evidence. A separate rerun of the
original loader recovered the same inner program as slot 64. Slot 4
delivered the same inner program as slots 36 and 100.
One exploratory four-edit projection attempt ended at the loader
displacement boundary after about 287 seconds elapsed. Its CPU meter was
lost at failure. The complete three-edit search was rerun and charged above.
Phase meters exclude startup outside each phase, orchestration gaps, editing,
unmetered development runs, reporting, packaging, earlier checkpoint
discovery and remote CI. Total development CPU is unknown.

## All 193 complete prices

The [original](evidence/builds.json), [repacked](evidence/cross.json),
[shared-history](evidence/routed.json) and [line-break](evidence/lines.json) ledgers contain the individual
component sizes and digests. The plus sign denotes the learned edit plan.
Add 0, 32, 64, 96, 128 or 160 to the subset for the six configurations.
Slot 192 is the separate 572,220-byte checkpoint in the component table. Subset bits 1, 2, 4, 8 and 16 correspond to
the five predictors in the first results table. The [projection
screen](evidence/outer.json) quotes the original reader on 125
proposals. [Source digests and the Lean transcript](evidence/proof.json)
bind the measurements to the implementation.

| Subset | Stream | Original | Original + | Shared | Shared + | Line | Line + |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 00 | 497,026 | 572,716 | 572,700 | 572,615 | 572,612 | 572,213 | 572,211 |
| 01 | 496,983 | 572,717 | 572,704 | 572,607 | 572,606 | 572,215 | 572,210 |
| 02 | 497,024 | 572,836 | 572,821 | 572,734 | 572,732 | 572,339 | 572,336 |
| 03 | 496,981 | 572,818 | 572,803 | 572,714 | 572,712 | 572,320 | 572,316 |
| 04 | 497,009 | 572,709 | 572,697 | 572,600 | 572,599 | 572,207 | 572,205 |
| 05 | 496,974 | 572,726 | 572,713 | 572,623 | 572,621 | 572,233 | 572,229 |
| 06 | 497,007 | 572,814 | 572,800 | 572,710 | 572,708 | 572,320 | 572,317 |
| 07 | 496,972 | 572,848 | 572,833 | 572,738 | 572,736 | 572,338 | 572,332 |
| 08 | 497,053 | 573,039 | 573,027 | 572,936 | 572,935 | 572,552 | 572,550 |
| 09 | 497,010 | 573,041 | 573,024 | 572,932 | 572,929 | 572,536 | 572,533 |
| 10 | 497,052 | 573,131 | 573,117 | 573,024 | 573,020 | 572,634 | 572,631 |
| 11 | 497,008 | 573,128 | 573,116 | 573,019 | 573,016 | 572,626 | 572,621 |
| 12 | 497,036 | 573,033 | 573,021 | 572,925 | 572,924 | 572,514 | 572,512 |
| 13 | 497,001 | 573,046 | 573,033 | 572,938 | 572,937 | 572,551 | 572,548 |
| 14 | 497,035 | 573,131 | 573,118 | 573,019 | 573,017 | 572,626 | 572,623 |
| 15 | 496,999 | 573,132 | 573,120 | 573,025 | 573,024 | 572,618 | 572,615 |
| 16 | 497,032 | 572,900 | 572,882 | 572,796 | 572,791 | 572,393 | 572,388 |
| 17 | 496,990 | 572,872 | 572,858 | 572,763 | 572,761 | 572,358 | 572,353 |
| 18 | 497,041 | 572,974 | 572,961 | 572,878 | 572,877 | 572,472 | 572,469 |
| 19 | 496,998 | 572,960 | 572,947 | 572,850 | 572,848 | 572,465 | 572,462 |
| 20 | 497,015 | 572,863 | 572,849 | 572,754 | 572,752 | 572,352 | 572,347 |
| 21 | 496,981 | 572,872 | 572,859 | 572,766 | 572,764 | 572,378 | 572,375 |
| 22 | 497,024 | 572,959 | 572,945 | 572,847 | 572,846 | 572,458 | 572,454 |
| 23 | 496,989 | 572,983 | 572,968 | 572,873 | 572,870 | 572,476 | 572,470 |
| 24 | 497,059 | 573,141 | 573,129 | 573,038 | 573,036 | 572,631 | 572,629 |
| 25 | 497,017 | 573,117 | 573,105 | 573,011 | 573,009 | 572,622 | 572,618 |
| 26 | 497,069 | 573,234 | 573,217 | 573,131 | 573,127 | 572,727 | 572,724 |
| 27 | 497,025 | 573,218 | 573,206 | 573,112 | 573,110 | 572,714 | 572,712 |
| 28 | 497,042 | 573,121 | 573,107 | 573,013 | 573,010 | 572,618 | 572,615 |
| 29 | 497,007 | 573,138 | 573,125 | 573,033 | 573,032 | 572,636 | 572,632 |
| 30 | 497,051 | 573,204 | 573,191 | 573,099 | 573,097 | 572,706 | 572,704 |
| 31 | 497,016 | 573,225 | 573,210 | 573,115 | 573,113 | 572,731 | 572,727 |

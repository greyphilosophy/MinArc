# Compact four-region Calgary reader

This opt-in optimizer reuses the exact four-region arithmetic stream from
[the prediction experiment](README.md). It checks the pinned executable
before extracting the complete payload. The teacher, rule, data order and
every byte of the payload stay fixed within the partition search.

| Build | Main | Packed | Fixed | ELF |
|---|---:|---:|---:|---:|
| Original four-region | 493,728 | 14,506 | 61,369 | 569,603 |
| Best ordinary link | 493,728 | 14,442 | 61,369 | 569,539 |
| Section collection only, original columns | 493,728 | 14,098 | 61,369 | 569,195 |
| Same collection, direct initializer and rows | 493,728 | 14,077 | 61,369 | 569,174 |
| Same plus specialized four-region rule | 493,728 | 14,070 | 61,369 | **569,167** |
| Matched unpartitioned control | 493,761 | 14,018 | 61,369 | **569,148** |

The optimized four-region reader saves 436 bytes. Of these, 429 also
disappear without changing the four-region expression along this path.
The unpartitioned control saves 431 against its 569,579-byte original.
The rule now costs 52 extra packed bytes and saves 33 stream bytes, for
a net cost of 19. No default reader changes. The fixed charge includes
37,467 geo, 4,573 side, 18,249 raster and 1,080 loader bytes. The packed
charge includes 4,800 geo bytes and all decoder constants. The four final
zero-fill bytes occupy no file space.

## Scope and evidence

The [ordinary menu](compact-plain.json) has the original, 16 combinations
of placement, comparison order, sign expression and table layout, and 19
single compiler switches on one specialization. The [section
menu](compact-trim.json) crosses the original and three specializations
with both layouts and both initialization strategies. The [separate
control](compact-control.json) uses the same four section and initialization
choices with the unpartitioned stream. All 56 generated files passed
complete length and unpacked inner image checks. Only the winners of the
last two groups are selected for full native execution. A handoff alone
does not establish recovery. Native receipts are recorded on the PR.

The compiler emits individual sections for functions and data. The
linker discards unreachable sections, explicitly retains the initializer
array and asserts its size is exactly one pointer. A preliminary build
without retention lost the initializer and failed handoff. It is excluded
from the menu. The tested direct call implements the one-element loop.

For each previous byte, steps 8, 0, 64, 2 become right shifts 19, 31,
16, 21 on the unsigned product p times (32767 minus p). The product fits
below 2^31. The sign still reverses at 16384. Hoisting the key to the
start of the byte uses the same eight history bits after unsigned wrap.
[Compact.lean](Compact.lean) proves these identities and the single-call
reduction. Regression tests compare generated C++ expressions with the
original correction on every key and probability. [CompactPrices.lean](CompactPrices.lean)
checks attained minima on the recorded complete charges. The measurements
are inputs to Lean. There is no claim of compiler correctness or optimality
outside these menus.

| Incremental stage | CPU seconds | Wall seconds | Peak process KiB |
|---|---:|---:|---:|
| Ordinary search | 125.395 | 138.283 | 96,844 |
| Section search | 59.059 | 69.834 | 96,816 |
| Matched controls | 14.541 | 15.501 | 96,844 |

The searches cost 198.995 CPU seconds including setup, compilation,
packing and handoff checks. Each job sums parent CPU and child user and
system time. Wall times overlap. The PR records native CPU and memory
separately. The failed exploratory link has no completed timing receipt.
These incremental totals exclude that attempt, the prior checkpoint and
partition search, development, tests, Lean and CI.

## Reproduce

Follow the [partition instructions](README.md) to create BENCH. Use
the same GCC 14.2 and binutils on Linux x86-64. Each output directory
must be new. Native commands pin the selected ELF against the archived
digest, use empty working directories and environments, disconnect stdin
and require exact output on all 14 manifest files, zero status and no stderr.
Keep generated executables and corpus data private.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" compact-four plain PLAIN BENCH
python3 "$cli" compact-four trim TRIM BENCH
python3 "$cli" compact-four control CONTROL BENCH
python3 "$cli" compact-four native TRIM CALGARY
python3 "$cli" compact-four native-control CONTROL CALGARY
python3 "$cli" compact-four audit
python3 -m unittest research.shortest_x86.predictive.test_compact
lean -DwarningAsError=true research/shortest_x86/predictive/Compact.lean
lean -DwarningAsError=true research/shortest_x86/predictive/CompactPrices.lean
```

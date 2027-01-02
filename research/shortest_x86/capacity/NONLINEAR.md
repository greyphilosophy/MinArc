# Nonlinear width bounds and book1

Run on Linux x86-64 with GCC 14.2 and Lean 4.19 from the repository root.

```sh
python -m research.shortest_x86.capacity.nonlinear /tmp/cal/book1 --jobs 3 --output /tmp/book.run > /tmp/nonlinear.json
python -m unittest research.shortest_x86.capacity.test_nonlinear
```

The serial entry is standalone.py --nonlinear INPUT OUTPUT. Keep the ELF local.

## What Lean bounds

Count consecutive byte pairs with a zero predecessor at startup. Keep histories
seen at least 256 times and edges with conditional frequency at least 1/8
or 1/16. These thresholds and the support floor are experimental choices.
The two relations have 106 and 217 edges. Renumber active output bytes in
ascending order and store each column as a natural number with one bit per
context for the generated kernel checks. The JSON retains original byte IDs.

For a one-hot input, any subset detector is a binary threshold unit with
0/1 weights and threshold one. An output fires if any connected unit fires.
Each hidden unit thus contributes a rectangle of positive byte pairs.
Two positive edges cannot use the same gate if a crossed edge is absent.
Repeatedly select the remaining edge with fewest conflicts (including itself,
ties in byte order), dropping all edges sharing a possible rectangle with it.
Lean checks the resulting pairwise incompatibilities and proves the lower
bound by injection. One detector per nonempty column proves the upper bound.

| Cutoff | Incompatible pairs | Column construction |
|---|---:|---:|
| 1/8 | 20 | 22 |
| 1/16 | 30 | 33 |

These are intervals for minimum exact threshold width. Signed softsign
recurrence, prior corrections and averaging across 32 experts change the
model. Transfer of those intervals to per-expert width is a search heuristic.
No other width is proved inferior. Histogram extraction, bitset packing,
compilation, byte measurements and recovery are empirical. Lean proves
bounds for the packed relations, coverage of both intervals plus control,
and minimum over the supplied complete ELF prices.

## Measurements

Keep the convergence winner's initial and final rates 64/64 and 1/64,
steering 15/16, and 32768-miss switch. Plans record count, width, steering
numerator and log2 switch budget. Price each at -Oz, then separately add
-fno-tree-ter or -fno-inline. Replayed the smallest ELF of each width with
empty environment, empty working directory and null stdin. Compared all
768771 bytes. The other 16 builds are priced only.

| Width | Stream | Other | ELF |
|---:|---:|---:|---:|
| 27 control | 238395 | 1944 | 240339 |
| 20 | 238518 | 1944 | 240462 |
| 21 | 238401 | 1944 | 240345 |
| 22 | 238341 | 1944 | 240285 |
| 30 | 238243 | 1944 | 240187 |
| 31 | 238273 | 1944 | 240217 |
| 32 | 238270 | 1944 | 240214 |
| 33 | 238279 | 1960 | 240239 |

Width 30 switches after 32951 bytes. Its entire gain is in the terminated
stream. Other bytes include headers, alignment, compiled shape, parameters,
initialization, model updates, arithmetic reader and output. No side files
or serialized relation. The writable segment including output rises from
119097475 to 131779075 bytes excluding stack. Width 22 reserves 97961475.
The endpoint and control batch took 76.7 seconds and the interior batch
62.2 seconds including replay, excluding proof checks. These are offline
costs on a shared runner. Encoding seconds are in the report.

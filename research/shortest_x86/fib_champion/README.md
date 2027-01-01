# Fibonacci vote on the width-64 retrieval champion

From the repository root, run

```sh
python3 -m optimization.x86 proof-search fib-champion audit
python3 -m optimization.x86 proof-search fib-champion bench OUT CONTROL FORECAST CALGARY
```

Use a fresh OUT, the PR 201 retrieval ELF and its pinned forecast (the
recall row in five_experts/grid.json), and the 14 originals matching
research/calgary.sha256. The benchmark first rebuilds the unmodified ELF
and requires byte identity. The audit checks committed charges, receipts
and certificate source. CI compiles both Lean modules in the axiom audit.

## Adaptation

PR 210 extrapolates the next loss difference by adding the previous two.
Here the first prediction p is the champion's unchanged 15-bit output.
The second moves it toward or away from the midpoint by
`min(p,32767-p) >> shift`. The expert still learns from every true bit
and keeps its own original loss gradient. No second model, external weights
or routing table are needed. Implied outcomes advance history at zero cost.

* Mode 0 uses the original Q24 loss difference, with a strict positive
  sum choosing the alternative.
* Mode 1 compares the products of the last two assigned odd probability
  masses. Common denominators cancel. This is the exact two-event
  likelihood comparison. It can disagree with rounded Q24 losses near
  ties. Both modes default to the champion on ties.

All positive shifts with a nonzero adjustment somewhere on the grid
are included. Shifts of 14 and above always yield zero. This fixes the
champion's column layout and original packing key. The conditional loader
optimization uses full-width comparisons when a 64 KiB boundary prevents
shortening. The extra 18 bytes are included in packed costs.

## Full Calgary

| Candidate | Arithmetic | Packed | Fixed | ELF |
| --- | ---: | ---: | ---: | ---: |
| Unchanged retrieval | 493023 | 14781 | 61369 | 569173 |
| Q24, softer, shift 7 | 493020 | 14959 | 61369 | 569348 |
| Product, softer, shift 7 | 493020 | 14891 | 61369 | 569280 |
| Product, softer, shift 8 | 493021 | 14888 | 61369 | 569278 |

The best payload saves three bytes. The best complete recurrence program
saves two payload bytes and spends 107 more on its reader. Fixed cost is
42,267 geometry bytes, 18,253 raster bytes and 849 other bytes under
the existing accounting identity. The selected ELF contains its own
decoder and has no external selector. Keep the unchanged control.

One continuous 3,141,622-byte tuning stream, 18,022,496 decisions with
8,064 implied. GCC 14.2 on x86-64, one search worker. The two successful
batches (12 then 40 variants) used 936.52 CPU seconds and 1,926.37 summed
wall seconds, including both setups, arithmetic readbacks and ELF builds.
This excludes prior forecast creation, development retries and separate
standalone verification. The cached trace is used only during search.
All 52 candidates passed arithmetic readback and loader handoff checks.

Lean checks recurrence state, step bounds, product range, the break-even
condition, coverage, attainment and minimality given the measured charges.
The proof trusts the measured ledger and does not verify machine code.
This minimum covers 52 recurrence programs and the unchanged control.
Other transforms, training changes and reader layouts remain open.

## Isolated reconstruction

Fresh runs with empty environment, no input and no forecast files
returned status zero, empty stderr and exactly the manifest originals.
Output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

| ELF | CPU seconds | Wall seconds | Peak KiB |
| --- | ---: | ---: | ---: |
| Control | 2551.06 | 3614.42 | 798364 |
| Product softer shift 6 (pilot) | 2445.57 | 3373.96 | 798620 |
| Product softer shift 8 | 1675.49 | 1678.39 | 798620 |

The runs overlapped other workloads under different levels of contention.
These timings do not establish a speed improvement.

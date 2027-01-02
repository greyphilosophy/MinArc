# Online neural ensembles

From the repository root on Linux x86-64 with GCC 14.2, binutils 2.44 and Python 3.11+:

    python research/shortest_x86/standalone.py --dual /path/to/book1 /tmp/book1.run
    python -m research.shortest_x86.capacity.dual /path/to/book1 --jobs 5
    python -m unittest research.shortest_x86.capacity.test_dual
    lean research/shortest_x86/capacity/Dual.lean

This opt-in raw-byte experiment competes with the fast standalone menu.
It does not use the multi-file Calgary transforms, learned dictionary or
frozen model traces. The earlier 179 KB result measured only a transformed
stream. This benchmark cannot establish a gain for that reader.

Every model uses the same order 0–4 count prior, bit tree and input.
The split comparison holds total width at 256. The four-expert sweep
varies aggregate width from 128 through 512. Expert weights start at zero. Distinct deterministic input perturbations
break symmetry. Ensemble members have separate embeddings, state and
output weights, sharing only the prior and decoded history. The 256-wide
control trains on the identical bit sequence. No model or side file is loaded.

* Parallel averages probabilities and trains each expert independently.
* Residual adds the second score to the first logit and trains the second
  expert on the combined prediction error.
* Specialized routes by whether the previous byte is ASCII lowercase.
  Both states advance and only the routed expert learns.
* Competitive blends using a per-bit-tree-node gate updated after each
  observation by the signed error times the difference in forecasts.

The JSON ledger measures 768,771 original bytes. The stream includes the
four-byte range flush. Reader bytes include all remaining ELF bytes, length,
initialization, architecture, parameters, routing, code and padding. The
selected ELF itself specifies the choice. RAM is the zero-initialized load
segment in bytes, including output, excluding stack and file mappings.
Timings are wall seconds under five-way concurrency and exclude compilation.
At total width 256, 4×64 saves 287 stream bytes and adds 208 reader bytes versus
1×256. Against 2×128 it saves 33 stream and 32 reader bytes. Across all widths, 4×96 wins. Sizes depend on the toolchain.

| Width split | Stream | Reader | Complete ELF |
|---|---:|---:|---:|
| 1×256 | 244573 | 1520 | 246093 |
| 2×128 | 244319 | 1760 | 246079 |
| 4×64 | 244286 | 1728 | 246014 |
| 8×32 | 244665 | 1728 | 246393 |

With four experts, 96 units save 89 stream bytes over 64 while adding
16 reader bytes. Moving from 96 to 128 adds 2 stream bytes, keeps the
reader size unchanged and reserves 16,908,800 more bytes of data memory.

| Shape | Stream | Reader | Complete ELF | Data segment |
|---|---:|---:|---:|---:|
| 4×32 | 244767 | 1728 | 246495 | 21871875 |
| 4×64 | 244286 | 1728 | 246014 | 38780675 |
| 4×96 | 244197 | 1744 | 245941 | 55689475 |
| 4×128 | 244199 | 1744 | 245943 | 72598275 |

Each architecture searches -Oz alone and with either -fno-tree-ter or
-fno-inline. The smallest complete ELF for each is executed with empty
working directory, empty environment and closed input (devnull). All ten
outputs and the fast baseline matched exactly. Only locally built images
are executed. The other twenty variants contribute sizes only.

Dual.lean models idealized fixed-grid combinations, training signals and
the gate direction. The certificate compares the 30 reported sizes. It
does not prove the floating-point implementation, actual measurements,
or a minimum beyond that menu. The specialized routing rule and all rates
are experimental choices.

## Exhaustive four-expert search

Run from the repository root with a locally available input.

    python -m research.shortest_x86.capacity.width_sweep /path/to/book1 --jobs 8 > sweep.json
    python -m unittest research.shortest_x86.capacity.test_width_sweep
    lean research/shortest_x86/capacity/WidthSweep.lean

This separate search keeps --dual fast. It tries every integer width
supported by dual.cpp (1 through 256) with four equally wide experts,
independent updates, equal averaging, fixed seeds and the same rates.
Widths are compile-time constants. No side data or stored weights are
needed. The benchmark uses raw book1, GCC 14.2 and the same three reader
options as the smaller comparison.

Each row in width-book1.json gives the width, arithmetic bytes, and three
complete ELF sizes in order (-Oz, then -Oz with -fno-tree-ter, then -Oz
with -fno-inline). Subtract the stream size from an ELF size to recover
its reader cost. The search rebuilds every minimum, checks its hash for
reproducibility and compares standalone output to the input in an empty
directory. Only verified minima are returned. Other entries are prices.

WidthSweep.lean checks ordered coverage and the exact minimum of the
recorded ELF sizes. The ledger test connects these numbers to the JSON.
Measurement and recovery remain external checks. The search does not
vary the number of experts, their learning rule, or the compiler beyond
these flags. An optimum for this input need not transfer to other files.

The minimum is 245,930 bytes at 4×104, including a 244,186-byte
stream and 1,744-byte reader. Width 256 comes second at 245,931.
Both use the same reader size, but the winner reserves 59,916,675
data bytes compared with 140,233,475. Widths 103 and 105 cost
245,934 and 245,932. The arc is locally useful but has a second
descent toward the upper boundary. No claim extends beyond width 256.

## Discrete slopes and scale

WidthSweep.lean uses the forward difference f(i+1) − f(i). Opposite
one-sided signs characterize weak local extrema. The slope of the
complete price splits exactly into stream and reader contributions.
For slopes increasing by between m and M per step (0 < m ≤ M), if the
first nonnegative slope is d+1 steps from i, then
d m < −slope(i) ≤ (d+1) M. Apply the same result to negative prices
for peaks. These hypotheses are local requirements, not assumed for
the measured curve. In particular the steps into 96 and 103 each save
one byte despite their very different distances from 104.

To distinguish small fluctuations from larger excursions, start tracking
a running low and switch to tracking a high only after a rise of at least
the chosen byte threshold, and conversely for a fall. Record the first
width attaining the extreme. Thresholds are descriptive choices. An
unconfirmed final descent is excluded, so the endpoint 256 remains open.

| Reversal threshold | ELF turns | Stream turns |
|---|---|---|
| 1 byte | 80 | 79 |
| 10 bytes | 64, 65, 104, 160, 170, 202, 245, 251 | 104, 160, 170, 202, 245 |
| 16 bytes | 104, 160, 170, 202 | 104, 160, 170, 202 |
| 20 bytes | 104, 160 | 104, 160 |

The scan describes these measured prices. It cannot identify the causal
mechanism, extrapolate past width 256 or certify a new router.

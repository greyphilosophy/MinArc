# Moving counts on Calgary
See [RESULTS.md](RESULTS.md) for the 334 measured candidates and verification scope.

This opt-in extension of MinArc's shortest_x86 search has two parts. The
specialist repacks the 30,024-byte decoder and seismic header prefix inside
the saved 571,670-byte checkpoint. Its remaining 557,441 bytes are copied
verbatim. The separate freestanding models operate on **all** 3,141,622
Calgary bytes. Both compete on whole Linux x86-64 executable length. Linux,
the CPU and stdout are the only runtime dependencies. The target is the
concatenation in research/calgary.sha256 order, without filenames.

Run from the repository root on a POPCNT-capable Linux x86-64 host with
GCC, Python 3 and Lean 4.19. Only run trusted local executables. Set
CAL to the unpacked corpus directory and BASE to MinArc-Calgary-571670.run.
The control hash is pinned in search.py. Use a new output directory.

```sh
set -eu
out=$(mktemp -d)
cp "$BASE" "$out/control"
m=research.shortest_x86.counts
python -m unittest "$m.test_counts" research.shortest_x86.dequant.test_dequant
lean -DwarningAsError=true research/shortest_x86/counts/Counts.lean
python -m "$m.bench" "$CAL" "$out"
python -m "$m.search" "$out/control" "$CAL" "$out"
python -m "$m.refine" "$out"
python -m "$m.spacing" "$out"
python -m "$m.verify" "$out" "$CAL"
lean -DwarningAsError=true "$out/Minimum.lean"
python -m "$m.replay" "$out/final" "$CAL" "$out/native.json"
```

## How the descriptions work

* A byte sliding window has an integer change equal to the incoming bit
  minus the outgoing bit. The specialist compares popcounts over the most
  recent byte, the most recent two bytes, and the previous byte minus the
  recent byte. Two cheaper contexts keep the two endpoint bits four or
  eight bits apart. They contain both the signed one-step change and the
  distinction between 00 and 11. They use existing mask machinery. After the first pass, refine.py
  tries twelve alternative learning rates on the best row and combines
  profitable mask changes in order of measured savings. spacing.py tests
  endpoint distances 1 through 16 in each initially empty mask, optionally
  adding the bit halfway back. The first pass already covers endpoint-only
  masks at distances 4 and 8.
* The independent models start with the previous byte, then use the
  difference between adjacent byte counts, or both counts recovered
  from 8- and 16-bit totals. Model 3 codes a four-bit count with adaptive
  probabilities and forces a zero or one whenever the remaining count
  requires it. Models 4 and 5 rank the byte by integer order among all
  bytes having that count. Model 4 bisects the rank interval with equal
  probabilities. Model 5 uses learned splits and a difference context.
  Context indices fold into a fixed table, so collisions are possible.
  The decoder updates positive/negative counters after each coded bit
  with a unit prior and halves both on reaching 4096. No fitted table
  or precomputed trajectory is available to the decoder.
* For correction, predict a 16-byte block by the previous block. The
  encoder checks the residual, codes an eligibility flag and falls back
  to the ordinary model if two or more symbols differ. For one error of
  magnitude e at zero-based j, two Reed–Solomon parity checks on the
  residual yield e and (j+1)e in GF(256), polynomial 0x11d. With e=0
  the copy is exact. Otherwise search the 16 locators. The direct control
  sends e and a four-bit index. The adaptive variants condition the flag
  on prior block differences and within-block transitions, then code a
  separate exact-copy flag before spending correction symbols. These
  checks correct prediction error only. They provide no transport
  protection for the executable.
* For width n, denominator d and average rounded half up to q/d, allowable
  counts satisfy 2qn ≤ 2kd+n < 2qn+2n. With d ≥ n there is at most one.
  With k ones in n bits, any width w inside the window has between
  max(0,k−(n−w)) and min(k,w) ones. Both extremes can be realized by
  filling the outside or inside first. Overlapping constraints can narrow
  the interval. Disjoint regions can still be statistically dependent.

## Scope

The control and every prefix proposal are rebuilt and checked by emitting
the recovered inner image. The winning unmodified loader and control are
also started and their actual post-exec images compared through Linux procfs.
That handoff check stops its children before the expensive shared decode.
The separate replay runs to completion. Direct models execute with the
packet embedded and its temporary disk copy removed. All candidates are
specialized at build time. There is no extra selector or external dictionary.
Old executables are unchanged and win ties.

Counts.lean proves the count identities, feasible interval characterization,
forced bits, precision guarantee, rank lookup, one-step learning identity,
finite nonzero syndrome uniqueness and minimum preservation. The locator
table check uses native_decide. Minimum.lean checks attainment and a lower
bound on the recorded byte lengths. These proofs do not verify compiler
output, timing, GCC floating-point behavior or global optimality. Calgary
is both tuning and evaluation data. No held-out compression claim follows.

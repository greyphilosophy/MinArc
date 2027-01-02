# Lean-guided architecture discovery

Run from the repository root on Linux x86-64 with Lean 4.19 on PATH,
Python 3.11+, GCC 14.2 and binutils 2.44. Use local trusted sources.
The benchmark used seven concurrent encoder jobs.

    python research/shortest_x86/standalone.py --discover book1 /tmp/book.run
    python -m research.shortest_x86.capacity.discovery book1 --jobs 7
    python -m unittest research.shortest_x86.capacity.test_discovery
    lean research/shortest_x86/capacity/Discovery.lean

The commands above provide two alternative search entry points. The test
regenerates and checks the measured Lean certificate from discovery-book1.json
without running the benchmark. The standalone reader needs no Lean, external
model, file metadata, dictionary or shared library. It writes the raw file
to stdout. This reader is independent of the transformed Calgary pipeline.

## Search and proof boundary

* Discovery.lean defines graph composition, shared prior and expert readout
  interfaces, a deterministic online transition, and a prefix execution law.
  The leaf counts are checked against the eight compiled templates. The
  new gated-pair template learns a gate between two means of two predictions.
* The formal derivative of squared residual along a mixture direction
  follows from the denominator-cleared quadratic expansion and the rational
  step remainder bound. Squared loss is a diagnostic proxy. For the byte
  objective we use signed finite differences, mixed interactions and a
  conditional second-difference bound. No smoothness of ELF size is assumed.
* Plugging and contracting equal subgraphs preserve readout inside the
  specified contexts. Learning stays identical under all-state agreement.
  The disagreement identity decomposes squared errors. None of these rules
  licenses deleting a predictor based on one observed gradient.
* Lean emits eight shapes × three widths × three output learning rates.
  The modes are single, parallel (2, 4 or 8), residual, ASCII specialist,
  gated pair and gate over two pairs. The rate numerator divides by 64.
  Embedding updates stay at 1/64. Width is per expert.
* If the best seed is at rate 3 and the last rate step reduced the full
  byte price, Lean extends its topology to a wider rate grid and smaller
  widths. It then proposes joint edits around the resulting best width and
  rate. Those edits include cross terms even when one edit looks bad.
  This is a search heuristic. No claim excludes unexplored topologies.
* Each row records [mode,count,width,rate numerator], stream including
  termination, three complete ELF sizes (-Oz, then with -fno-tree-ter or
  -fno-inline), selected ELF hash and writable segment bytes including
  output. Subtract stream from total for code, ELF headers, padding,
  initializers, routing and framing. No learned weights are transmitted.
* Lean selects a minimum and checks the ordered plan list, price accounting,
  attainment and lower bound across every recorded compiler option. The
  winning image must rebuild identically and recover every input byte
  with empty environment and working directory and stdin from /dev/null.
  Only the winner must execute. Measurements and equivalence between the
  abstract semantics and floating-point machine code are outside the proof.

## book1

72 seed plans, 24 expansions and 23 joint edits yielded 357 ELF prices.
The seed winner was 8×64 at 3/64 (245,417 bytes). Expansion found 8×32 at
6/64 (245,001). Refinement found 8×31 at 6/64 (244,993). The previous
4×104 at 2/64 reproduced its prior hash and 245,930-byte price. The
921-byte stream saving and 16-byte reader saving include all file costs.
The winning data segment is 37,723,875 bytes. Only the leading topology
received extra trials, so the final ranking cannot isolate topology from
training rate or search allocation.

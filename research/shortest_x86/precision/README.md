# Minimal precision on the Calgary decision streams

This is an opt-in experiment for the MinArc x86-64 Calgary self-extractor.
[RESULTS.md](RESULTS.md) reports the complete executable prices. Two
questions have different answers.

## How coarse can a measurement be?

Let k be the number of ones in n positions. Measure the mean by
rounding d k / n to the nearest integer with ties upward. Write Q(k)
for that integer. If the decoder already knows that L ≤ k ≤ H, the
least usable positive denominator is the first d satisfying

    Q(H) − Q(L) = H − L.

It suffices to test d from max(1,H−L) through n. In that range each
count increment changes Q by zero or one, so matching the endpoint
difference rules out all collisions. The inverse is L + Q(k) − Q(L).
Binary search would be unsound. With n = 8, the counts 3 and 4
separate at d = 1, collide at d = 2 and separate again at d = 3.

At decode time the previous n−1 bits leave two possibilities, k or k+1.
The rounded label is Q(k) plus the next bit. Changing the label alone
cannot save a bit. The model uses the minimum d as a context derived
from the already decoded suffix. No precision schedule is transmitted.
Main and object predictions use separate integer bias accumulators
indexed by d. The underlying teacher still learns the actual bit.
Line breaks split the existing column/word model on whether d = 1.
Histories start at zero. The side history resets at each file.
The 4-, 8- and 16-bit models run on each domain separately and together.

## How many interval averages suffice?

Fix a nonempty binary string with r maximal constant runs. Count a
measurement as the rounded average on one contiguous nonempty interval.
Fix all the queried intervals and precisions when comparing possible
strings. Allow no other observations. The minimum number for this
particular string is **floor(r/2) + 1**.

1. Represent bits as increments of prefix counts. At each internal run
   boundary an adjacent 01 can become 10 or vice versa. Only one prefix
   count changes. Flipping the first or last bit gives the corresponding
   endpoint perturbation, up to an additive constant. Every one of the
   r+1 positions must therefore be an endpoint of some query. A query
   has just two endpoints. Rounding cannot recover a missing endpoint.
2. Complement the bit alphabet if the first bit is one. In the oriented
   string there are floor(r/2) one-runs. For each, certify that the span
   is full. The smallest denominator distinguishing length m from m−1
   ones is floor(m/2)+1. Also query the entire string at the smallest
   denominator separating its count k from k+1. Monotonicity caps the
   total at k. The marked spans already contain k ones, forcing every
   remaining position to zero. For a complemented string take the
   average of the inverted labels, or use the corresponding reversed
   quantizer with ties downward on the original labels.
3. Equivalently, if half-up rounding on the original alphabet is required,
   certify zero-runs with denominator ceil(m/2), and use a lower bound
   separating k−1 from k for the original total. The number of intervals
   is unchanged.

This is a count of measurements, not a minimum message length. The
intervals depend on the string. In a binary alphabet the starting bit
and transition positions already determine the entire string. The
boundary builds charge for them using the teacher to code the first
symbol and subsequent change indicators. A file reset on the side
restarts that representation with an absolute symbol. Object bits
implied by earlier decoded resource records still update the state.
The measured interval counts refer to each concatenated domain without
external hints. The stream coder can exploit such hints. It never
assumes that the decoder receives free positions, counts or labels.

## Reproduction

Use the repository root, Python 3, GNU patch, GCC/G++ 14.2, binutils,
Lean 4.19.0, Linux x86-64 with POPCNT and procfs. Only use the trusted
checkpoint. BASE is MinArc-Calgary-571618.run, CAL the 14 files in
research/calgary.sha256, CACHE the unpacked MinArc-Precision-Traces.zip
directory. The cached forecast records are little-endian (uint16 p,
uint8 file, uint8 bit). The side event records have six little-endian
uint32 fields (file, distance, previous class, next symbol, output
offset, decision). Five fixed markers are skipped. Both caches and
the checkpoint are hash pinned.

```sh
set -eu
out=$(mktemp -d)
mod=research.shortest_x86.precision
src=research/shortest_x86/precision
python -m unittest "$mod.test_precision" research.shortest_x86.counts.test_counts research.shortest_x86.dequant.test_dequant
lean -DwarningAsError=true "$src/Precision.lean"
lean -DwarningAsError=true "$src/Intervals.lean"
python -m "$mod.search" "$BASE" "$CAL" "$CACHE" "$out"
python -m "$mod.boundary" "$BASE" "$CAL" "$CACHE" "$out"
python -m "$mod.replay" "$BASE" "$CAL" "$CACHE" "$out"
python -m research.shortest_x86.counts.replay "$BASE" "$CAL" "$out/native.json"
python -m "$mod.certificate" "$out" "$CAL"
lean -DwarningAsError=true "$out/Minimum.lean"
```

The templates are MinArc deltas against rate_synthesis/newer and
dequant/stream/src. They combine the earlier obj2 resource fields,
jump entries, line-width model and compact loader from the Calgary
fork and regime experiments. The 571,618-byte checkpoint is retained
unchanged. The rebuilt loader uses the assembler's failure branch
target instead of the checkpoint's one-byte displacement difference.
The valid input paths produce identical inner images. All loaders
include the reader, mask digits, payload, ELF headers and four final
zeros supplied by the Linux mapping. No shared external decoder,
trace, filenames or selector is needed for the winning executable.

Precision.lean proves the integer-grid criterion, inverse, minimum,
two-label identity, saturation threshold and uniqueness of the span
and gap counts. Intervals.lean proves the endpoint perturbation lower
bound for binary prefix paths, plus the arithmetic of the construction
given alternating runs. The run partition itself is computed in C++
and checked on short strings in Python. Minimum.lean verifies the
price comparison. The proofs do not verify the native compiler,
machine code, corpus-specific forecasts, timings or global optimality.

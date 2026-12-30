# Selecting seeds, transforms and corrections

Build General as usual with Python 3.11+, zlib and the native tools. The
new search is opt-in and can be combined with `--residual` or `--bank`.

```sh
bash core/build.sh
python3 minarc.py compress original original.min --reconstruct -j 1
python3 minarc.py decompress original.min restored
cmp original restored
python3 selftest.py
bash proofs/check-v1.sh
```

The default encoder is unchanged. Each chunk compares a full G candidate
with the incumbent packet, including any other options selected on the
command line. Only a strictly smaller result wins. Every G winner must
decode byte for byte before publication. A winning chunk upgrades the
archive to MNA6, which needs the new decoder. The new reader also accepts
MNA1 through MNA5 and the pinned legacy FJX2 reference.

## What the search covers

* Each 64 KiB page compares raw bytes, adaptive segmentation, and a graph
  of up to eight fixed blocks. The last page and its last block may be short.
* Every block can be an independent seed, priced as literal, raw DEFLATE
  or segmented data. Any other block, including a later one, can predict
  it directly or in reverse. Two other blocks can jointly predict it by
  XOR. A perfect prediction needs no correction. Otherwise the record
  carries the raw DEFLATE stream of the XOR difference.
* [Edmonds' algorithm](../optimization/reconstruction.py) contracts cycles
  among the cheapest incoming edges. The virtual root represents standalone
  records. There is no predefined seed count or designated first seed.
  After expansion, the encoder checks the schedule and a matching lower
  bound from the prices of directed cuts. Each nonempty cut must be
  entered at least once. If all two-parent actions respect the same cut
  prices, that certificate proves the result for the expanded menu too.
* Otherwise, subset DP adds one target at a time whose parents are all
  available. Each state is a set of recovered blocks. All ways to reach
  that set recover identical data. The best cost to each state is sufficient
  because records do not share entropy state. The solver checks all legal
  Bellman inequalities and a feasible path of matching cost. This takes
  at most 256 states and 232 retained actions per page. The generic solver
  permits 12 nodes. It has exponential worst-case complexity.
* [Segmentation](../optimization/segments.py) runs on whole pages and on
  individual seed blocks. At 256 bytes or more, candidate cuts include the
  quarters and both ends of the longest constant run of at least 32 bytes.
  The endpoints always qualify. Each elementary interval and the entire
  input screen lags 1 through min(255, floor(length/2)) at eight positions
  when nonconstant and at least 32 bytes long. Retain the best lag per
  order with at least three matches and always include first differences.
  Every interval between cuts tries the union of its cells' proposals,
  plus the whole-input screen on the full span. The DP chooses the
  cheapest partition including the cost of restarting. This finds patterns
  absent from an initial training prefix.

These optima apply to the measured menus. Predictions, cuts, page boundaries,
block sizes and entropy codecs outside those menus could improve them.
A general program minimum, joint CPU optimization, and shared decoder costs
are outside the objective. Compression can be much slower on large inputs.

## MNA6 byte layout

All multibyte fields are little-endian. MNA6 keeps the 48-byte MNA header
and 40-byte member frames. Bit 31 of the chunk-size field indicates the
presence of a persistent bank member. Mask it off before checking the usual
1–64 MiB range. When set, earlier non-bank members, including G, must also
advance the bank using reconstructed bytes. No new flag byte is stored.

The G member starts with ASCII G. The output length determines the number
of pages. Each has a mode byte (0 raw, 1 segmented, 2 graph) and uint16
body length minus one. The member frame and file header retain the stored
and recovered digest checks.

A segmented body concatenates records until the page or seed length is
reached. Each record stores uint16 decoded length minus one, uint16 body
length minus one and one mode byte. Modes 0, 1 and 2 store literal data,
raw DEFLATE, or a single fill byte. Modes 3–5 use the following predictors,
in order, with one lag byte w followed by raw DEFLATE of seeds and errors.

| Order | Predicted byte at i | Seed length |
| --- | --- | ---: |
| 1 | x[i−w] | w |
| 2 | x[i−w] + x[i−2w] | 2w |
| 3 | x[i−w] − x[i−2w] + x[i−3w] | 3w |

The predictor works modulo 256. Keep the seed prefix and subtract predictions
from the rest. Add them back in order during recovery. Modes 6–8 reverse
the input before prediction and the reconstructed output after replay.

A graph uses the smallest power of two at least max(128, ceil(page size/8))
as block width. Each record stores uint8 target index, uint8 parent bit
mask, uint8 mode and uint16 body length. Records are in reconstruction
order. Targets determine file order. Mask zero permits literal, DEFLATE
and segmented modes 0–2. Modes 3 and 4 predict exactly in normal and
reversed order. Modes 5 and 6 also apply corrections. Reversal is permitted
only with one parent. Reverse before truncating or zero-padding each parent
to target width. Reject missing dependencies, duplicate targets, bad modes,
bad lengths, trailing bytes and malformed deflate streams. All DEFLATE
streams use raw framing without a zlib wrapper.

## Verification and scope

[Reconstruction.lean](Reconstruction.lean) proves dependency-safe replay,
XOR recovery, same-dependency pruning, the two lower-bound rules, and
non-regression of the fixed-frame byte ledger. [Segments.lean](Segments.lean)
proves byte arithmetic, seed preservation, forward and reverse reconstruction,
concatenation and the least cost of the supplied segment menu. Lean checks
the certificate rules independently of the algorithms finding certificates.
The Python implementation, completeness of candidate generation, assignment
of prices, parser, native code and DEFLATE remain outside Lean.

The proof suite regenerates two certificates from a measured 384-byte page
of three blocks. Python replays both plans before emitting the prices. Lean
checks the single-parent optimum of 399 record bytes and the expanded
optimum of 271. Only the smaller alternative beats storing this page raw.
To try a different small input, run the following from the repository root
with the pinned Lean toolchain. Kernel evaluation can be expensive for
large tables. Ordinary CLI compression does its checks in Python.

```sh
build=$(mktemp -d)
mkdir "$build/proofs"
export LEAN_PATH="$build"
lean -o "$build/proofs/Reconstruction.olean" proofs/Reconstruction.lean
python3 -m optimization.graph_proof small.bin > "$build/Page.lean"
lean --root="$build" "$build/Page.lean"
```

For an independent integer-programming check, add `--milp` to the
`optimization.graph_proof` command. It requires SciPy with `optimize.milp`
and does not affect normal compression. One binary variable selects each
record. Require exactly one per target. Integer ranks are in [0,n−1] and a
chosen record must have a greater rank than each parent. Sorting by rank
gives a feasible schedule. The integer solver has a 30-second limit per
menu. Python checks the chosen records against the integer lower bound
and replays both streams before emitting Lean. A timeout or discrepancy
fails the check. On the eight-block two-parent example this reproduced
24,616 and 16,424 record bytes respectively. The smaller three-block
example was also kernel-checked with this alternative solver.

## Same-machine comparison

Run `python3 -m optimization.bench_reconstruction` in a checkout containing
commit f2576d5. [Receipts](../evidence/reconstruction.jsonl) include hashes,
compiler and runtime versions, CPU, elapsed seconds and individual peak RSS.
Each file got its own archive, 8 MiB chunks and one thread. Both CLI runs
decoded exactly. The DEFLATE control prices one whole-page compressed record
with all frames or a literal member, whichever is smaller.

| Input | Bytes | Default | DEFLATE control | With reconstruction |
| --- | ---: | ---: | ---: | ---: |
| Late recurrence | 4,096 | 1,553 | 1,528 | 173 |
| Two-parent pattern | 65,536 | 49,820 | 65,625 | 16,516 |
| Base README | 8,130 | 4,353 | 3,910 | 3,910 |
| /bin/echo | 43,432 | 19,313 | 17,426 | 17,220 |
| Mixed | 63,850 | 32,029 | 29,839 | 29,495 |
| Repeats | 23,552 | 264 | 196 | 163 |
| Noise | 32,768 | 32,857 | 32,857 | 32,857 |

The first two rows are targeted development examples. The remaining five
are small checks, with overlap in the mixed case. No corpus-wide improvement
is inferred. The README result is fully explained by DEFLATE. Single-run
encode/decode CPU totals were 12.78/2.76 seconds by default and 12.50/0.71
with the option. Timing varies with load. The new search does extra work
and these samples cannot establish encoder speedup. The late example pays
81 segment bytes, 3 page bytes, 1 tag, 40 frame bytes and 48 header bytes.
All results assume a shared decoder, Python, zlib and installed native tools.
They exclude the software itself and any optional proof artifacts.

The JSON reconstruction counters describe all candidate pages in raw,
segmented, graph order. Tree counts, DP counts, seed counts and two-parent
savings describe internal comparisons even when the candidate loses.
Only wins and the CLI output size describe the ultimate archive selection.

## Research background

The graph construction follows Bhattacherjee et al.,
[Principles of Dataset Versioning](https://escholarship.org/uc/item/9j11c770),
in particular the directed storage problem. The cycle contraction follows
Jack Edmonds, [Optimum Branchings](https://nvlpubs.nist.gov/nistpubs/jres/71B/jresv71Bn4p233_A1b.pdf).
Bidirectional copies and grounded reconstruction are related to
[Computing NP-hard Repetitiveness Measures via MAX-SAT](https://arxiv.org/abs/2207.02571).
The implementation is original Python and Lean under MinArc's MIT license.

# Neural corpus partitioning and order search

This is an opt-in research mode for the differentiated 32 by 32 raw-byte
reader. The existing default and transformed Calgary compressor are unchanged.
The input is a positional sequence of 1–14 nonempty files. The order of
arguments determines output order, never the neural training order.

From the repository root with GCC 14.2, Lean 4.19 and Python on Linux x86-64,
use a fresh output file. Allow roughly 143 MB of writable model and output
storage per concurrent Calgary process, plus stack, toolchain and host costs.

    pkg=research.shortest_x86.capacity
    set -- /tmp/cal/{bib,book1,book2,geo,news,obj1,obj2,paper1,paper2,pic,progc,progl,progp,trans}
    python -m "$pkg.neural_order" "$@" --jobs 4 --output /tmp/corpus.run > /tmp/report.json
    python -m unittest "$pkg.test_neural_order"
    python research/shortest_x86/standalone.py --neural-order /tmp/cal/book1 /tmp/pair.run --next-file /tmp/cal/book2 --order-jobs 2

The driver runs Lean and replays the selected local build before writing
the archive. Stdout of the Linux executable is LE32(file count), one LE32
length per file in argument order, and the concatenated original byte strings.
All offsets, length constants, boundary actions, code, alignment, ELF headers
and arithmetic termination are in the charged file. The receiver needs no
proposal generator, Python, compiler, external dictionary or model weights.
File names, permissions and timestamps are not represented. Do not run
untrusted images.

## Proposal and selection rules

All candidates use 32 experts of width 32, differentiated contexts and
class reweighting, 248/256 steering, initial rate 1 and late rate 1/64
after 32768 bit misses. The arithmetic coder continues across every boundary.

1. Canonical and reverse file order with continuous learning.
2. The interval DP from CORPUS_ORDER.md proposes a document traversal and
   regions using zlib only at search time. Compare continuous state, clearing
   history and hidden activations between regions, and clearing all predictor
   state including counts, embeddings, output weights and the miss clock.
3. Full predictor restart at each file in canonical order. The reader and
   arithmetic interval are still shared.
4. Follow the DP traversal, retaining state across links that save more than
   0 or 128 proxy bytes against coding the next document cold. Otherwise
   restart the predictor. The thresholds are proposals, not pruning rules.
5. Split concatenated bytes at equal-fraction boundaries using floor(size /
   65536) windows clamped to 1–64. Start with the histogram minimizing total
   L1 distance and greedily visit the nearest unused histogram. Break ties
   by original index. Compare continuous prediction and restarting when L1
   distance exceeds one mean window length. Merge contiguous destinations
   without a reset in the segmented proposal. These cuts can cross files.

For each proposal the encoder learns from every byte of the actual traversal.
The three readers use -Oz alone, with -fno-tree-ter, or with -fno-inline.
Choose minimum ELF size, retaining the first tied plan. The winner is run in
an empty directory with empty environment and stdin from /dev/null. Check the
whole frame, including the 60-byte Calgary length header, byte for byte.

## Certificate scope

A span uses an exclusive stop and zero-based destination. The reader embeds
cumulative traversal ends and destination starts with a high reset bit.
NeuralOrder.lean proves that a permutation of an exact contiguous interval
cover visits every byte position once. It also proves reset comparison,
conditional state synchronization and minimum selection given measured
prices. The generated proof checks all covers, reset modes, sums and three
prices per row. Python checks plan identity, input hashes and selected ELF.
Neither C++ equivalence nor global neural optimality is claimed. In particular
the finite-state zlib bound is not a bound on a neural trajectory.

To regenerate the proposal list and verify the checked-in measurements
without training, use the same zlib runtime (1.4) and source files.

    python - <<'PY'
    import json
    from pathlib import Path
    from research.shortest_x86.capacity import neural_order as n
    files=[Path('/tmp/cal',name).read_bytes() for name in n.CALGARY]
    report=json.loads(Path(n.__file__).with_name('neural-order.json').read_text())
    print(n.verify_report(files,report))
    PY

Encoding and replay times in seconds reflect concurrent execution. RAM in
the ledger is the winning build's writable ELF segment per plan, including
output, excluding stack. Offline search, proof checking and compilation
are not shipped. Null decode times indicate that a candidate was priced
without an independent full-corpus replay.

## Calgary results

All 14 files, 3141622 input bytes. Each row uses its cheapest of three
complete binaries. The two minima are distinct binaries of equal length.

| Traversal | Resets | Stream | Reader | ELF |
|---|---:|---:|---:|---:|
| Canonical | 0 | 1004564 | 2136 | 1006700 |
| Reverse | 0 | 948752 | 2232 | 950984 |
| DP order | 0 | 950915 | 2232 | 953147 |
| DP, short reset | 13 | 951799 | 2296 | 954095 |
| DP, full reset | 13 | 879401 | 2456 | 881857 |
| Canonical, full reset | 13 | 879401 | 2456 | 881857 |
| Transfer threshold 0 | 2 | 940728 | 2456 | 943184 |
| Transfer threshold 128 | 4 | 943414 | 2456 | 945870 |
| Histogram order | 0 | 942632 | 2424 | 945056 |
| Histogram order with cuts | 2 | 933901 | 2648 | 936549 |

The first minimum uses the DP traversal with 14 singleton groups. Its stream
saves 125163 bytes against continuous canonical learning, paying 320 more
reader bytes for net savings of 124843. The canonical full reset ties it.
There is no evidence of additional order savings after full reset here.
The best interior split beats the continuous canonical reader by 70151 bytes.
The histogram proposals use 47 windows, coalesced to 39 output spans.

Both minima use -Oz -fno-tree-ter. Writable size is 142606386 bytes per
reader. The winner is an experimental raw-byte reader and is larger than
the 569139-byte transformed historical reader in PR 226. No production
default was changed. The 30-build minimum says nothing about untested
architectures, permutations or the transformed compressor.

The two winning readers and the canonical control reproduced the complete
3141682-byte frame. Under shared load they took 233.296 seconds (DP resets),
249.227 seconds (canonical resets), and 325.119 seconds (continuous canonical).
The sum of ten concurrent encoder durations was 2721.150 seconds. These
are process wall durations, not CPU time or end-to-end latency.

## Probability schedules

Append `--probability-order` to either neural-order command above to price
12 schedules and 36 builds. Without it the original 10 schedules remain.
Replay uses the report's probability flag to regenerate the same menu.

* Probability sorts by the fraction of set bits in Q16 with stable ties.
  From zero this minimizes absolute tick travel (ProbabilityOrder.sortedOptimal).
* Conditional uses byte histograms from at most 4096 bytes on each side
  of a boundary. Under Laplace smoothing each destination byte costs
  ceil(log2((256 + tail length)/(1 + tail count))). A cold start costs
  eight bits per byte. Internal resets add eight proxy bits. Both choices
  leave the same last document, so the cheaper edge suffices. A cached
  subset search minimizes this proxy in O(n² 2^n) time and O(n 2^n) space.

ProbabilityOrder.lean proves the generic recurrence, state sufficiency and
conditional regret bounds. The Python cache is tested against brute force,
not formally refined to Lean. No uniform neural error bound is assumed.
No proxy score prunes a measured schedule. NeuralOrder checks the minimum
over the submitted builds including reader, schedule and stream. Neither
the search code nor its probability tables are shipped in the decoder.
Run python -m unittest research.shortest_x86.capacity.test_probability_order
from the repository root with Lean on PATH.

## Full Calgary probability benchmark

Measured at `599f5da72d5d499cab84b43c359077b0f066a5a7` with GCC 14.2.0 on Linux
x86-64 and Lean 4.19.0. Use the 14-input command above with
`--probability-order --jobs 3` (replace the original job count).
The [ledger](probability-order.json) includes hashes and all 36 sizes.
Each row uses the smallest static ELF from the default, -fno-tree-ter
and -fno-inline builds. Reader includes the ELF, framing, order and reset
metadata and all non-stream bytes. No external dictionary or weights.
This is the raw 32 by 32 experimental reader, separate from the specialized
Calgary champion.

| Schedule | Stream | Reader | Total | Above minimum | Replay seconds |
|---|---:|---:|---:|---:|---:|
| canonical | 1004564 | 2136 | 1006700 | 124843 | 433.409 |
| reverse | 948752 | 2232 | 950984 | 69127 | — |
| ordered | 950915 | 2232 | 953147 | 71290 | — |
| short | 951799 | 2296 | 954095 | 72238 | — |
| fresh | 879401 | 2456 | 881857 | 0 | 399.25 |
| independent | 879401 | 2456 | 881857 | 0 | 516.601 |
| transfer0 | 940728 | 2456 | 943184 | 61327 | — |
| transfer128 | 943414 | 2456 | 945870 | 64013 | — |
| content | 942632 | 2424 | 945056 | 63199 | — |
| segments | 933901 | 2648 | 936549 | 54692 | — |
| probability | 936546 | 2200 | 938746 | 56889 | 274.872 |
| conditional | 938851 | 2456 | 941307 | 59450 | 467.959 |

Fresh and independent tie. The first minimum is fresh. All ten original
schedules matched their prior three build sizes and winning ELF hashes.
Bit-density sorting saves 67,954 bytes over canonical. The conditional
proxy requested no internal resets. Neither new proposal improved the
incumbent. Lean checked the minimum over the submitted 36 measured prices
and exact span coverage. The hashes, builds and execution results are
empirical. There is no claim of optimality over other orders or models.

The harness called proposals, measure, check and verify_report, retaining
each selected ELF locally. It separately replayed the five indicated
images in empty directories with empty environments and closed input.
Each matched the entire 3,141,682-byte frame including 60 header bytes
and 3,141,622 payload bytes in the original order. All 14 input hashes
matched. The ledger test checks the numeric certificate without the files.
To regenerate proposals from the originals, call verify_report with the
ordered byte strings and parsed ledger.

Three measurement workers under shared load, plus a concurrent independent
replay. Wall time 2213.745 s from proposal generation through the last replay,
including 72.323 s for initial proposals. Aggregate CPU 2298.66 s
including compilation, verification and five replays. Excludes input
acquisition, separate tests and CI. Summed encoder wall time
3466.618 s overlaps across workers. Largest child
in the main run 395588 KiB RSS, distinct from the ELF writable segment
(142,606,386 bytes for every schedule).

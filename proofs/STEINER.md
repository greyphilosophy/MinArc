# Bounded Steiner reconstruction in MinArc General

Use `python3 minarc.py compress input archive --steiner` and the usual
`python3 minarc.py decompress archive restored`. This is an opt-in search
because it prices many alternative records. It runs after the usual
member selection and includes the old G page options. `--reconstruct`
alone keeps the previous behavior. A G page with mode 3 requires an
updated General reader. Older pages preserve their encoding. No learned
state crosses the archive boundary without being paid for.

## Five operations

* **Steiner choice.** Partition each 64 KiB page with the existing
  deterministic rule into at most eight terminals of at most 8192 bytes.
  Solve the directed tree without an auxiliary node. Rank destinations
  by their root-edge cut charges, breaking ties by index. Form at most
  two disjoint triples in that order. Take the bitwise majority of each
  triple (short blocks are zero padded) as a potential hidden node.
  Deduplicate against terminals and prior hypotheses. The menu allows
  zero or one such node per page. With a fixed hub, serialize it first,
  then solve the tree with hub references available as root edges.
* **Recursive edges.** At each allowed split, compare the existing
  literal and raw DEFLATE options with three two-node trees. The halves
  can be independent or a seed on either side followed by the XOR
  correction. Each subtree makes its own decision. Seeds allow two
  levels and corrections one. A split requires even length at least 64.
  At five bytes or less a leaf cannot lose to a split. All child
  lengths, tags, and split headers are included.
* **Shared predictor.** One decoded prototype can predict several
  terminals. The encoder pays once for its actual value and charges
  every reference and residual. There is no implicit access to source
  blocks. The decoder only reads previously restored parents.
* **Dual guidance.** Existing cut prices guide prototype generation.
  For terminal i, let Lᵢ be the sum of the charges of cuts containing i
  and hᵢ the entire cost of its new edge from the hub. The new root
  edge can violate the old cut inequalities by at most
  dᵢ = max(0, Lᵢ − hᵢ). For a prototype costing F and original tree
  optimum B, a lower bound is F + B − Σ dᵢ. Each destination can be
  charged at most once. A negative bound is valid but uninformative.
  If the bound reaches the best current cost, skip the tree solve.
  A negative reduced edge cost alone never establishes an improvement.
* **Bidirectional search.** From a padded or truncated parent try identity
  and reversal. From the target try identity and bitwise complement.
  An exact meeting gives a one-byte path through two commuting
  involutions. Otherwise transmit a recursive XOR patch. The shortest
  matching path is always cheaper than a nonempty correction.

[Lean](Steiner.lean) extends [Reconstruction](Reconstruction.lean) with
a minimum over solved optional-node branches, recursive cost ordering
and XOR recovery, shared setup costs, a cut potential adjusted for unpaid
discounts, and the reversible meeting law. Python checks actual tree
witnesses. The model assumes the measured edges and fees. Lean does not
verify Python, zlib, the source files, or the native decoders.

## Wire format

G members start with a one-byte G tag. The existing three-byte page
header stores a mode and little-endian body length minus one. Page
mode 3 consists of ordered records with one byte each for destination
and parent followed by a two-byte little-endian payload length. Terminal
ids are 0 through 7. Id 8 is an optional first seed. Parent 255 means a
root. Other parents must already be decoded. Exact path codes 0 through
3 combine a reversal bit and a complement bit. Code 4 precedes a
correction. Recursive root or correction records use byte 0 for literal,
1 for raw DEFLATE, and 2 through 4 for left seed, right seed or independent
halves. Splits include a two-byte first-child length. The decoder derives
the remaining length from its enclosing record and limits expansion.

## Reproduction

Run `bash proofs/check-v1.sh` with Lean 4.19.0 and the normal prerequisites.
The benchmark uses the same trusted caches as [the search
controller](CONTROLLER.md). NumPy is needed only for trace screening.
Use fresh output directories. The decoder may run concurrently on the
cached control provided the files are checked for byte identity before
using its timings.

```sh
python3 screen_steiner.py cache/Calgary cache/Calgary.events
for name in Calgary Canterbury; do
  python3 benchmark_steiner.py "$name" cache "$name-run"
  python3 minarc.py decompress "$name-run/selected" "$name-restored" -j1
  cmp "cache/$name" "$name-restored"
done
```

The benchmark checks the six input offers against their recorded
digests, runs automatic selection and the extended reconstruction
competitor, then reprices every generated prototype without pruning.
The audit checks all new branch optima with a separate subset dynamic
program and requires identical page bytes. The graph candidate itself
is replayed even if it loses. Only measured legacy options enter the
comparison. The legacy solver can use two parents. Its multi-parent
edges are not combined with mode 3 within a page. The certificate
excludes other prototypes, multiple simultaneous hubs, ungenerated
edges, other block layouts and arbitrary programs.

## Measurements

[Full receipts](../evidence/steiner.json) and [Lean arithmetic checks](SteinerResults.lean)
cover each complete stream as a single 8 MiB chunk. The cached Calgary
trace's 20,202,864 bit labels matched the 2,525,358-byte main group.
None of the eight prototypes on the four highest forecast-loss pages
cleared its setup cost. The full runs then included all regions.

| Measurement | Calgary | Canterbury |
| --- | ---: | ---: |
| Input bytes | 3,141,622 | 2,810,784 |
| Legacy G archive | 1,065,552 | 600,087 |
| Expanded G archive | 1,065,552 | 600,087 |
| Selected archive, unchanged | 622,288 | 328,858 |
| Pages | 48 | 43 |
| Prototypes ruled out / tested | 94 / 94 | 85 / 85 |
| Prototypes with positive edge savings | 5 | 13 |
| Cached native encode CPU seconds | 1,174.462 | 964.181 |
| Fresh replay and selection CPU seconds | 196.504 | 217.436 |
| Total charged encode CPU seconds | 1,370.966 | 1,181.617 |
| Independent audit CPU seconds | 17.048 | 22.925 |
| Fresh decoder CPU seconds | 504.534 | 410.140 |
| Fresh decoder wall seconds | 1,474.932 | 1,203.957 |
| Peak decoder RSS, KiB | 169,456 | 169,016 |

All 91 pages preferred the existing segmented option. The encoder
therefore kept the previous JX01 member in each case. Each size includes
a 48-byte header and 40-byte frame. G competitors also include a byte
for G and three per page. The full-stream minimum is over the retained
General offers and the generated G portfolio. No claim extends to the
whole set of possible descriptions. The standalone synthetic control
uses eight noisy versions of a random template. Its G archive shrank
from 14,391 to 13,548 bytes, including an 8,197-byte shared seed record.
This control isolates G and is outside the two-corpus totals.

The ledger's page rows are [legacy body, no-hub tree, new tree minimum,
proposals]. Each proposal lists [seed charge, possible discount, unpruned
price, skipped in first pass]. Native and image costs come from the
[image control measurements](../evidence/image-refinement.json) using
the trial reader and offers whose hashes match the controller cache.
Shared native stages are charged once per corpus, including discarded
offers. Fresh decodes ran concurrently on the cached wires. The new
outputs were compared byte for byte with those wires and the recovered
bytes with the full inputs. Timings come from a shared Linux x86-64
machine, CPython 3.12, GCC 14.2, one decode thread. The ledger separates
stage wall times and peak RSS. Concurrent and historical stages do not
define one cold wall time. Including 7.723 CPU seconds for screening,
verification and the two audits, total benchmark CPU was 3,515.055 s.
Build, proof checks, unit tests and development runs are separate.

The installed component list totals 922,152 bytes, including the shared
reader. The incremental encoder/reader code totals 7,515 bytes.
The JX01 reader set is 204,126 bytes and the graph-capable reader set
is 229,915. With one shared JX01 reader the two selected archives cost
1,155,272 bytes. These installed sizes exclude Python, shared libraries,
bytecode caches and research utilities. No optimizer, cache or proof is
embedded in either archive.

The benchmark baseline is commit e5e3c48a6b9f6e3019c4a1a2aee3fe9fcd11fc10.
PR #61 merged during the run. This branch preserves that later color
work, but the timing and installed-size ledger refer to the measured
baseline with this extension. No color-channel rerun is included.

# Proving corpus partition and order choices

The two opt-in reference codecs test different assumptions. Neither changes
the x86 reader. Both store lengths and ordering, recover original byte
strings by position, and require a shared decoder. Prices exclude that
decoder and filesystem metadata. These are not self-extracting Calgary
submission sizes.

## Arbitrary history

CorpusOrder.lean proves that every grouping of adjacent atoms into nonempty
regions, followed by any permutation, is generated and no others are.
Positions distinguish duplicates. The reconstruction theorem assumes that
the coded atom values have already decoded correctly. The exhaustive
optimizer accepts any natural-valued price, including a complete ELF size.
For a fixed partition the Bellman theorem checks lower bounds for an
explicit state machine. Identical states allow prefix dominance; pruning
requires a lower bound on every remaining transition. A counterexample
shows why a neural predictor cannot generally be summarized by its last
document. An empirical average is insufficient for safe pruning.

The small oracle uses 1–5 equal-fraction blocks of concatenated input,
a one-byte start/length descriptor per region, a three-byte prefix and
four bytes per file length. It flushes zlib at a region boundary while
keeping the dictionary. Lean supplies the exhaustive menu and checks
coverage and the winning size against the measured ledger. Every archive
is decoded and compared with all original inputs.

| Blocks | Plans | One stream | Best original-order split | Best unrestricted |
|---:|---:|---:|---:|---:|
| 4 | 49 | 1027485 | 1026060 | 1026060 |
| 5 | 261 | 1027485 | 1026183 | 1025790 |

The five-block optimum uses regions [4], [0], [1,2,3] with zero-based IDs.

## Document boundaries and a finite state

The second search uses up to 14 whole documents. A region can contain any
consecutive run of input documents. Each run starts a fresh zlib stream
with only the preceding document's final 32768 bytes as dictionary. The
first run uses no dictionary. This restriction makes the edge costs exact
for this codec. The remaining document mask and last document determine
the available transitions and their prices. The mask strictly shrinks.

On Calgary the optimizer visited 114689 states and priced 1015 transitions
including 105 starts and 182 directed single-file transitions. The optimum
has 14 singleton regions. Its 1020483 bytes include 58 header bytes and
14 region descriptors. One stream costs 1027484 bytes and the best split
without reordering costs 1022821. The 7001-byte saving divides into
4663 from partitioning and 2338 more from reordering.

OrderBound.lean checks a lower bound independently of the DP. Assign a
value to each document, a potential to each predecessor and a nonnegative
charge to each of five document subsets. Every route must enter each subset.
A local inequality covers each run, with potentials cancelling between
runs. Lean checks feasibility, exact coverage by the witness, all local
inequalities, and equality of the witness price and bound. The generator
checks that the table contains every legal predecessor and contiguous run.
The arithmetic proof is conditional on the supplied table. It does not
verify zlib, Python, the file parser or the measured edge sizes. The optional
LP search only proposes integer witnesses. Failure to find one is inconclusive.

## Reproduction

From the repository root use Lean 4.19 on PATH, Python and zlib (measured
with runtime 1.4). SciPy is only used for fresh dual certificate discovery.

    pkg=research.shortest_x86.capacity
    python -m unittest "$pkg.test_corpus_order"
    python -m "$pkg.order_certificate"
    set -- /tmp/cal/{bib,book1,book2,geo,news,obj1,obj2,paper1,paper2,pic,progc,progl,progp,trans}
    python -m "$pkg.corpus_order" "$@" --atoms 5 --output /tmp/atoms.bin > /tmp/atoms.json
    python -m "$pkg.document_order" "$@" --certify --output /tmp/docs.bin > /tmp/docs.json

Use fresh output paths. Both modules expose decode(blob) returning the
original list of byte strings. To verify both small ledgers without data:

    python - <<'PY'
    import json
    from research.shortest_x86.capacity import corpus_order as c
    for name in ('order-four.json','order-five.json'):
        r=json.loads(c.MODEL.with_name(name).read_text())
        c.certify(r['atoms'],r['ledger'],r['plan'],r['total'])
    PY

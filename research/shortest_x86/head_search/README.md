# Five switches for shared word prediction

The x86-64 optimizer and the portable worker generate the same recurrent model,
except for the scalar square-root instruction. Keep 4 × 512 units, 32 neighbors,
one 80-dimensional word projection and 4,096 slots fixed. Each model name is
`h` followed by its two-digit decimal mask. Add these values to combine switches.

| Bit value | Mechanism | Change |
|---:|---|---|
| 1 | Shared hidden state | At each byte mix half the old lane with one quarter of the four-head lane mean. All heads read the same snapshot. |
| 2 | Specialization | Give the first three heads one history key each and the fourth all three. Apply the same mask to gradients. |
| 4 | Learned routing | Track each head's squared probability error in two coding groups with a 1/32 moving average. Weight logits by 2 minus this risk. |
| 8 | Independent rates | Multiply the readout and recurrent error by 0.50, 0.75, 1.00 and 1.25 respectively. These are fixed per-head rates. |
| 16 | Residual learning | Fit each new correction against the probability from the cumulative logit through that head. Use the final sum. When routed, scale each term by half its importance. |

## Screening evidence

Run from the repo root with Python 3.11+, GNU g++ and a previously verified
Calgary SIGNALS file. The optional screen uses a fresh output directory.

    python3 research/shortest_x86/frontier_cli.py head-search audit
    python3 research/shortest_x86/frontier_cli.py head-search screen NEW_DIRECTORY SIGNALS

[prefix.json](prefix.json) records the binary log loss on the first 65,536
teacher events starting from empty state. All 32 masks and the incumbent ran.
The best two were h15 (27,486.26091337 bits) and h11 (27,486.26966374).
The h00 control cost 27,488.62537785 bits. These differences are tiny.
Preserve both controls, all five isolated changes and the full combination
alongside the two leaders. The other 23 masks are deferred on budget grounds.
A prefix cannot establish full-stream dominance.

[HeadSearch.lean](HeadSearch.lean) checks the measured top two, abstract
integer update properties and the strict price bound. It does not establish
C++ floating-point equivalence. For this pinned 569,173-byte incumbent the
arithmetic stream plus packed reader must fit in 507,803 bytes after accounting
for 61,369 fixed bytes. A lower bound on reader size can exclude a model only
when the full stream plus that bound exceeds the budget.

## Spark agent handoff

Use the same new PR #204 checkout on both Sparks. Keep outputs private.
Use an absolute path to the previously verified SIGNALS and a fresh output
directory on each host. No need to download a new teacher. Run one CPU job
per host, with no GPU dependency. On spark-c8ad set SHARD=0 and on spark-cc28
set SHARD=1. Run from the repository root.

    set -euo pipefail
    umask 077
    git rev-parse HEAD
    g++ --version
    python3 --version
    python3 -m research.shortest_x86.head_search.search audit
    ionice -c 3 nice -n 19 python3 -m research.shortest_x86.head_search.search emit "$OUT" "$SIGNALS" "$SHARD"

| Host | Ordered models | First control main bytes |
|---|---|---:|
| spark-c8ad | incumbent, h01, h04, h16, h15 | 493,023 |
| spark-cc28 | h00, h02, h08, h31, h11 | 493,532 |

Each shard validates the input and its own control hash, replays all
18,022,496 events per model, codes the two groups and checks arithmetic
decoding against the trace. The four zero bytes after termination provide
lookahead only. The arithmetic replay skips 8,064 implied bits. It covers
the 12 main files of full Calgary. GEO and PIC use separate fixed paths in
native packaging. Both controls have known hashes. The eight new forecasts
require native confirmation. Report any failure without relaxing checks.

Return the ten small JSON receipts with host, commit, compiler version and
failures. Preserve the ten 72,089,984-byte .forecast files privately alongside
their receipts. Each reported max_packed_to_win is a budget, not measured ELF
size. A negative value rules out a strict win even with a free reader.

## Native completion

Collect only the .forecast and .json pairs in one private CACHE directory.
Use the same checkout on Linux x86-64 with the original PR 99 seed and
14-file Calgary directory. Use a fresh, executable WORK directory.

    python3 research/shortest_x86/frontier_cli.py head-search resume "$WORK" "$SEED" "$CALGARY" "$CACHE"

This rebuilds the models from checked-in source, checks transferred hashes
and stream sizes, prices four layouts per model and runs the cheapest ELF
for each serially. The native run compares every recovered byte before
selecting the lowest measured total across 40 layouts. Allow substantial
time and memory for standalone recovery. No new full-run result or minimum
is claimed by the prefix screen.

# Five switches for shared word prediction

[Dense gated recurrence, width and schedule results](dense/README.md)

[Joint 22,000-word tier boundaries and widths — Spark instructions](TIERS_SPARK.md)

[Compact long20 and 22,000-word Spark benchmark](COMPACT.md)

[Joint search, Spark agent instructions](JOINT_SPARK.md)

[Run the twelve-forecast Spark diagnostics](DIAGNOSTICS.md)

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
C++ floating-point equivalence. For this 569,139-byte single-bank benchmark the
arithmetic stream plus packed reader must fit in 507,769 bytes after accounting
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

## How far can routing the four existing forecasts go?

The single-bank control from main uses 493,002 arithmetic bytes, 14,768
packed bytes and 61,369 fixed bytes. Its 569,139-byte total supersedes
the 569,173-byte PR control as the target. Workers already running at
5659209 should finish unchanged. Subtract 34 from their reported
max_packed_to_win to compare with main. The newer worker reports the
revised budget directly. The two hash controls are unchanged.

From the merged checkout, supply the single_keep forecast and the original
four-head bench directory. Optional extra arguments are raw forecasts on the
same event sequence. No corpus or ordered forecasts are stored in Git.

    python3 -m research.shortest_x86.head_search.oracle SINGLE_KEEP BENCH [EXTRA_FORECAST ...]

For each coded decision, give the selector the outcome in advance and
minimize the Q24 charge from quant/envelope.cpp. Skip the same 8,064
implied decisions as the arithmetic coder. The arithmetic stream emitted
by that selector attains the rounded lower bound in each of the four rows.

| Cumulative menu | Minimum main bytes | With 61,369 fixed and zero packed bytes |
|---|---:|---:|
| Main single-bank | 493,002 | 554,371 |
| Add PR recall control | 490,765 | 552,134 |
| Add shared4096 | 479,408 | 540,777 |
| Add shared22000 | 474,246 | 535,615 |

The last row would cost 550,383 bytes at main's packed size, even assuming
zero additional routing cost. That is a hypothetical budget. Decoding this
hindsight stream would require information about the choices. It is not a
standalone archive. Even with the entire packed section free, the gap to
the repository's 511,909-byte witness is 23,706 bytes.

The bound also applies to a mixture whose final quantized probability
stays between the frozen forecasts at every event. The scanner checks
nonincreasing charge over all 32,768 observed-symbol probabilities.
The Lean proof assumes that property, the measured pointwise minima and
the arithmetic envelope inequality. It verifies summation, rounding,
and the resulting gap. Neither the scan nor the machine code is certified
by this proof. New predictions outside the interval, feedback into model
state, transforms, different fixed charges or a different coder can change
the bound. No optimal hidden dimension follows from this experiment.

## Twelve frozen forecasts

[Full replay](https://github.com/greyphilosophy/MinArc/actions/runs/53200146987)
regenerated all forecasts from the pinned teacher on a Linux x86-64 runner.
The first four matched their archived hashes. All ten Spark benchmark models
matched the supplied individual arithmetic lengths. Exact ARM64 forecast
identity still needs the [Spark check](SPARK.md). No forecasts were uploaded.
The [receipt](twelve.json) contains the hashes and cumulative measurements.

| Added in order | Individual stream | Hindsight floor | Hindsight replay |
|---|---:|---:|---:|
| single_keep | 493002 | 493002 | 493002 |
| incumbent | 493023 | 490765 | 490765 |
| h00 | 493532 | 479408 | 479408 |
| shared22000 | 493560 | 474246 | 474246 |
| h16 | 493213 | 470973 | 470973 |
| h02 | 493335 | 469164 | 469164 |
| h15 | 493339 | 468013 | 468013 |
| h11 | 493339 | 468009 | 468009 |
| h31 | 493397 | 466958 | 466959 |
| h08 | 493461 | 466509 | 466510 |
| h01 | 493484 | 466012 | 466012 |
| h04 | 493532 | 466012 | 466012 |

The minimum for these twelve frozen traces is 466,012 arithmetic bytes,
8,234 below the four-way relaxation. All 18,022,496 event identities were
checked, including the 8,064 implied bits. Each replay decoded the 18,014,432
coded outcomes with the selected probabilities. Only the final cumulative
minimum is independent of insertion order. The h31 and h08 intermediate
rows have a one-byte gap between lower and upper bounds.

The [Lean proof](Twelve.lean) assumes the measured per-event minimum charge
and the arithmetic envelope. The C++ scan and range-coder execution supply
external evidence. With free selection and zero packed bytes, the current
61,369 fixed bytes still give a floor of 527,381, or 15,472 above the
511,909 witness. At 14,768 packed bytes the total would be 542,149.
No selector, architecture optimum or standalone archive achieves these
hypothetical totals here. Results apply only to the aligned frozen menu
or in-range probabilities under the same arithmetic assumptions.

## Joint correction search

The [joint benchmark](JOINT_SPARK.md) runs through the x86-64 frontier with
the existing twelve-model cache. The [Lean model](Joint.lean) covers failure
bucket separation, gate fallback, marginal diversity, context indexing,
overlap, the finite price comparison and strict packed budget. It assumes
the observed charges and does not certify the C++ implementation.

A [four-forecast pilot](joint_pilot.json) covered the full 18,014,432 coded
events. All 37 streams decoded. The best gated plan (2) cost 492,958
arithmetic bytes. The raw long20 plan (33) cost 492,927 bytes. Their gains
over 493,002 were 44 and 75 bytes before selector and reader costs. At one
plan byte, the raw plan needs at most 14,841 packed bytes to win. All twelve
forecasts must be present for the Spark benchmark. Their wider spread may
change which plan wins.

## Gated predictor bounds

[Champion gates](CHAMPION_GATES.md) compares three Calgary recurrent
decoders and gives a necessary gain threshold for adding a predictor to
the twelve-forecast menu. It includes Lean verification instructions.

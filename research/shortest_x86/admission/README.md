# Online vocabulary admission and eviction

This opt-in Calgary experiment combines the [cross4096 word model](../vocabulary/README.md)
with a shared spelling lookup and two calibrated residual coefficients.
The prediction scan already visits every exact match. It remembers the
matching ID for training at the next delimiter. Only misses are inserted,
so two live entries cannot have the same spelling. The recurrent and word
coefficients are 0.625 and 0.75. The FIFO image reproduces the earlier
private 569,449-byte candidate exactly.

## Decisions

All policies fill the first 4,096 slots in order. A hit updates its
existing slot. An overlong word trains the unknown class without insertion.
After training on a completed eligible miss, advance the circular cursor
even if admission fails. The retention score is the learned per-word bias
plus the learned bias indexed by bit lengths of age and use count. The
first-observation score uses slot 33 of the age table (age 1, uses 1)
and zero word bias. Only the decoded past is used.

* **fifo** replaces the cursor entry.
* **admit** rejects replacement if the cursor entry scores strictly higher
  than a newly initialized word.
* **evict** compares the cursor entry with the entry 2,048 positions away
  and replaces the lower scoring one. Ties go to the cursor.
* **joint** applies admission to that lower scoring candidate.

No additional learned arrays or transmitted decisions are needed.
The existing bias updates learn from prediction errors. Their use for
retention is a heuristic. The pair theorem assumes fixed ordered scores
and maximizes the retained sum for this one decision only. Future word
occurrences, model adaptation and compressed length are separate questions.

## Full Calgary

Each model generated 18,022,496 fresh main predictions from cached teacher
signals. The arithmetic reader checked 18,014,432 coded decisions. The
remaining 8,064 are implied. Both physical layouts include the decoder,
parameters, arithmetic payload and all side streams. Linker accounting adds
42,267 seismic and 19,102 other fixed bytes to main and packed sizes.
See [followers](../followers/README.md) for the physical partition.

| Policy | Main | Best packed | Columns | Rows | Pair CPU s |
|---|---:|---:|---:|---:|---:|
| FIFO | 493661 | 14419 | 569449 | 569456 | 428.941 |
| Admission | 493647 | 14477 | 569493 | 569503 | 507.307 |
| Eviction | 493697 | 14494 | 569560 | 569576 | 421.867 |
| Joint | 493719 | 14480 | 569568 | 569589 | 527.670 |

Admission saved 14 arithmetic bytes but added 58 packed bytes.
Eviction increased both costs. FIFO wins on these eight measured images.
Calgary was used for tuning. No generalization or unrestricted minimum is claimed.

## Reproduction

Run at the repository root with GCC 14.2, Python 3.12 and Lean 4.19 on
Linux x86-64. Use the private 569449 image or either verified predecessor
(569632 from followers or 570198 from suffix) as SEED. Only their identical
side data is reused. SIGNALS is the pinned 576719872-byte suffix teacher
trace. CAL contains the manifest originals. Use a new directory for each run.

```sh
python3 -m optimization.x86 admission audit
python3 -m unittest research.shortest_x86.admission.test_policy
python3 -m optimization.x86 admission bench SEARCH SEED SIGNALS
python3 -m optimization.x86 admission native VERIFY SEED SIGNALS CAL
```

Native checks the winning image alone with empty environment, stdin and
working directory apart from the executable. Keep the outputs private.
CI checks the policy fixtures, Lean and ledger without rebuilding the corpus.
Lean covers score ordering, the single decision, table indices, unchanged
slots and the finite price minimum. Python checks hashes, layout coverage
and price accounting. Measurement, compiler correctness, floating point
and native execution are outside Lean.

## Verification and cost

The winner reproduced all 3,141,622 bytes across 14 originals. Its
[successful receipt](native.json) reports 1,355.717 wall seconds,
1,338.699 CPU seconds and 778,012 KiB child peak RSS. The earlier
[interrupted attempt](interrupted.json) ended on SIGKILL before output
after 451.773 CPU seconds. Cause unknown. Pair CPU times include setup,
signal verification, prediction, arithmetic checks and both complete links.
The four pairs consumed 1,885.784 CPU seconds. The measured total including
both standalone attempts was 3,676.256 CPU seconds. Wall times overlap.
Prior teacher and seed production, development, tests, Lean and CI are
excluded. Only the winner underwent standalone replay.

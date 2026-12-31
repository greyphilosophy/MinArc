# Generating the 18 shared predictors from decoded blocks

This is an offline experiment on the [PR 62 menu](../proofs/STEINER.md).
The production reader requires a stored hub as the first record. The
experiment reuses its bit operations, parent predictions and recursive
residual codec, but introduces a diagnostic record that can refer to
already decoded terminals. No production format or default changes.

| Measure | Calgary | Canterbury |
| --- | ---: | ---: |
| Distinct hypotheses with positive savings before seed cost | 5 | 13 |
| Exactly regenerated | 5 | 13 |
| Cheaper dependency-valid trees | 0 | 0 |
| Smallest gap to prior page even granting a free independent hub | 291 B | 8,819 B |

Each original prototype is a bitwise majority. For each bit, select x
unless both y and z differ from it. Equivalently compute
`x XOR ((x XOR y) AND (x XOR z))`. The experiment found exactly one
generating triple per hypothesis. A 4-byte record holds id 8, the
three-parent mask, and a zero payload length. The decoder has to recover
all three parents first. In every case the cheapest schedule with that
record cost four bytes more than the ordinary no-hub tree. Keeping the
hypothesis optional restores the previous minimum.

A second test supplied each single source or XOR of two sources plus a
recursive correction, using the mask and a nonzero length. It checked
all 36 choices per hypothesis. Even the cheapest patch cost more than
the largest possible link saving for that hypothesis. The best feasible
patched result was still 1,267 bytes worse than the no-hub tree. No
single V step, simple reversal/complement path or two-source XOR alone
reproduced a hub.

For each recipe family the subset DP tracks all decoded terminals and
the hub. Every record adds one bit to the state, so dependencies cannot
cycle. The check verifies Bellman inequalities, recovers the hub, and
compares all page bytes to the source. Removing all hub dependencies
and making the seed free provides a lower bound for this fixed set of
outgoing links. Even that bound loses to the prior segmented pages.
These comparisons are per hypothesis. Several hypotheses belong to the
same page and their gains cannot be added.

[Measurements](../evidence/generated-hubs.json) include CPU, wall time and
peak RSS for the final search and replay only. Page indices are zero-based.
`tree` excludes the shared node, `free` is the free independent hub price,
`charged` includes the triple recipe, and `early` includes the best patch.
`legacy` is the previous G page body. All alternatives share the same
outer framing. The diagnostic records are internal to the experiment.

Run from the repository root with the two full streams named Calgary
and Canterbury in the cache directory. Input hashes and baseline prices
are checked against the original ledger.

```sh
python3 -m unittest research.test_generated_hubs
python3 -m research.generated_hubs cache
```

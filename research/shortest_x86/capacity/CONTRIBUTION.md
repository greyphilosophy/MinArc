# Conditional contribution after retraining

This is a leave-one-out study of the 72-available, 64-active width-30 reader
on book1. Contributions are conditional on all other slots and on this
particular schedule. They need not add up to the ensemble's total gain.

## Reproduction

Use Linux x86-64, GCC 14.2 and Lean 4.19. Run from the repository root.

```sh
python -m research.shortest_x86.capacity.contribution /tmp/cal/book1 --jobs 7 --output /tmp/book.run > /tmp/contribution.json
python -m unittest research.shortest_x86.capacity.test_contribution
```

The serial standalone.py entry is --contribution. Keep executables local.
The encoder uses native instructions with contraction disabled. The images
target baseline x86-64. Reduce the job count to lower memory use.

## Reading the report

The control is row 0 (plan ID 72). Row i+1 drops zero-based physical slot i.
Slots 0–55 are shared. The previous byte's parity chooses slots 56–63 or
64–71. No renumbering, replacement, seed change or rate tuning. Excluding
a private slot changes the denominator only when that bank is selected.
The global miss count and phase transition evolve independently in each run.

For every bit, the control encoder also recomputes each active omission's
mean in the original float order, including 16-bit quantization. Unselected
private experts contribute zero direct loss on that bit. With positive
values denoting a cost of removal, let F be the full loss, V the loss
with that vote excluded on the original trajectory and R the loss after
training without the slot from the beginning.

* Direct contribution is V − F.
* Feedback is R − V. It includes changes in the phase clock and later
  learning even on positions where the slot is inactive.
* Retrained contribution is R − F. All three are measured in ideal bits.
* Add the change in coder rounding and termination to get the stream delta,
  then add the reader delta. Only these last measured totals select the winner.

Quarter bins have boundaries at multiples of floor(n/4), with the remainder
in the last bin. The raw four-bin losses and direct deltas are retained
alongside the rounded summaries. Position-dependent floating-point log loss
is empirical. The Lean model proves the structural decomposition for additive
fixed-grid scores and the complete cost identity in microbits.

## Executable pricing

The strict implementation skips recurrence, prediction and both updates of
the omitted slot. A second implementation zeros its vote before aggregation
but lets it compute into its own unused tensors. The latter trades redundant
computation for fewer branches. Surviving lanes interact only through the
same masked mean and schedule. The count prior sees the same true bits.
Lean proves masking and trace simulation given live-state preservation.
The compiler, floating-point implementation and that preservation invariant
are outside the proof. Neither layout reclaims the disabled slot's storage.
The writable segment including output reserves 290299075 bytes excluding stack.

Each implementation has three stripped static ELF prices in order -Oz,
-Oz -fno-tree-ter and -Oz -fno-inline. The control has no second implementation.
The sizes field takes the cheaper implementation per flag. The skip and
isolated arrays preserve all prices. Headers, padding, masks, arithmetic
termination, initialization, routing, learned updates and output are included.
No external data are needed. Search, compilation, tracing and Lean checking
are offline costs. Encode and replay times are seconds under shared load.

Lean checks ordering, coverage of the 72 omissions plus control and
the minimum among 435 supplied build prices. The result does not cover
multi-slot deletions or other schedules. The control and cheapest omission
from each implementation family are replayed with null stdin, empty
environment and empty working directory. Other variants are priced only.

## Findings

[All 72 slot effects](OMISSIONS.md) are measured against the identical
239741-byte control from the capacity study. Retraining changed the sign
of the ideal loss difference 55 times. All 32 shared slots upweighted on
non-lowercase contexts looked harmful in the frozen vote and helpful after
retraining. Among the 24 shared slots upweighted on lowercase contexts,
22 showed the reverse. One of the 16 private removals improved retrained
loss. This association alone does not isolate a causal mechanism within the
training rule. The phase switch moved by −13 to +66 bytes.

23 removals shortened the stream and 17 reduced total bytes. All 17 were
in the lowercase-upweighted shared group. Slot 47 is the best single
omission in both implementations. Its immediate vote is useful, costing
45.57 bits to drop with fixed learning. Subsequent learning saved 536.48
bits, yielding a net ideal saving of 490.92 bits. The coded stream saved
62 bytes. The phase switch moved from position 33190 to 33207.

| Configuration | Stream | Other | Total |
|---|---:|---:|---:|
| Control | 237589 | 2152 | 239741 |
| Skip 47 | 237527 | 2232 | 239759 |
| Isolate 47 | 237527 | 2168 | 239695 |

The winner still executes 64 lanes and averages 63 votes. Removing the
same lane from computation lost 18 bytes against control. The price
difference is specific to this implementation. The 73 encodes and
initial build pass took 33m12s with seven workers. A second pass relinked
the packets and checked byte equality of the cheapest explicit-skip
images against the first pass. Control and winning images stay local.

## A prospective overtraining test

The omission table cannot diagnose overtraining. In Contribution.lean,
UpdateEffect records the stronger branch's loss minus the weaker branch's
loss at three points. The two branches begin from the same checkpoint.

1. Apply the normal update versus a reduced update to the same completed
   training block. Re-score that past block without further training.
2. Compare the same expert's future loss on identical observations, each
   scored before learning. Include only visits where that expert votes.
3. Compare the ensemble's future loss on every observation. Track the
   phase transition separately so a switch can be distinguished from a
   change in weights.

A negative fit difference with positive future expert difference flags
overtraining on that window. If the expert's future performance holds or
improves but ensemble performance worsens, flag interference instead.
The removalInsufficient theorem constructs both possibilities with equal
ensemble loss differences. Repeat over multiple disjoint windows and
check for distribution changes before attributing a pattern to the
learning rate. The fit score cannot save any transmitted bytes. Charge
any policy or reader costs against the prospective gain. This diagnostic
is a model for a follow-up experiment. The removal run did not measure
these paired updates.

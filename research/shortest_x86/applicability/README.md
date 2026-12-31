# Applicability of reversible predictors

This opt-in x86-64 search accepts arbitrary bytes. It keeps the existing
literal, period and raw DEFLATE selector unchanged. No default archive
format changes. Learned statistics live only at the encoder.

## What survives a loss

The inventory contains identity, ten lag differences and all 55 unordered
pairs with repetition. A difference preserves the first w bytes and
subtracts the byte w positions back modulo 256. The reader reverses the
two stages in reverse order on a private copy of each 32 KiB block. The
DEFLATE window must retain its transformed bytes across output boundaries.

* Each block gets a feature bin from distinct byte count and adjacent
  repeats on up to 4096 prefix bytes. History stores counts, signed byte
  gains against identity and positive improvement over the better parent.
* The three leaders by average gain plus interaction bonus advance.
  Two slots go to the least tested remaining plans in the same bin.
  Bring both parents of a pair along to measure the interaction. Losses
  affect priority only. Use --explore to change the extra slot count.
* Fixed reader and mandatory framing alone can exclude a whole family
  when they already cost at least the incumbent. No empirical screen
  removes entries from the inventory.
* For the reset stream, use independent raw DEFLATE fragments with
  byte-aligned full flushes before each boundary and a final finish.
  Each block can minimize its own price. Try the same plan sequence in
  a continuous stream as an additional measured candidate. There is no
  separability assertion for that stream.

The applicability certificate records the fixed cost F, available saving
S and signed margin S − F. Here F is the linked reader including ELF and
length field, plus four count bytes and two lag bytes per block. S is the
entire legacy executable length minus the compressed stream length.
The transformation wins exactly when S exceeds F. A verified upper bound
on fragment costs can also certify a sufficient condition for another
input. A shared feature bin alone provides no such guarantee.

[Applicability.lean](Applicability.lean) proves retention, accumulation,
budget bounds, parent comparison, reversal laws, exclusion by floor,
break-even pricing, sufficient bounds, separability and fallback.
[Prices.lean](Prices.lean) checks both finite minima. The audit reconstructs
schedules and decisions from the block ledgers. For exhaustive rows the
committed prices are in catalog order to avoid repeating permutations.
Compiler behavior, zlib, native execution and future generalization remain
empirical.

## Calgary and transfer results

| Full corpus run | Block evaluations | Encode CPU seconds | Winner bytes |
|---|---:|---:|---:|
| Cold | 844 | 7.936 | 1,022,532 |
| Trained on the same 14 members | 720 | 6.451 | 1,022,532 |
| Exhaustive reset grammar | 6,336 | 49.695 | 1,022,532 |

Each run compared the unchanged 1,022,532-byte DEFLATE baseline with a
1,101,169-byte reset image and a 1,022,720-byte continuous image. This
gives nine measurements with repeated prices. All three runs matched.
The 96-block fee was 2,011 + 4 + 192 = 2,207 bytes including all reader
costs. The per-member search improved geo from 70,142 to 69,723 bytes.
Its available saving of 2,442 bytes exceeded the 2,023-byte charge by
419. The other thirteen members kept the prior selector.

On independent synthetic seeds, a second-order walk taught the optimizer
to apply lag one twice. With exploration disabled, the next seed reused the
learned pair and went from 33,009 to 12,162 bytes. This is a positive
transfer example for that generator. The warm Calgary run reused the same
data and is not independent validation.

The specialist separately prioritizes deferred filters by carried mean
plus uncertainty radius. Two previously unpriced filters (351 and 204)
yielded 570,606 and 570,557 bytes at best. The [prior 50](../recurrence/calibration/README.md)
and four new images give a bounded minimum of 570,198 bytes.
The four new images had arithmetic readback and loader checks. For the
unchanged specialist winner the run checked the seed hash and compared
saved standalone stdout to all fourteen originals again. Its prior native
execution was reused. Other branches and untested plans are outside both
certificates.

## Accounting and reproduction

The [general run](results.json) used 106.729 CPU seconds and 199.009 wall
seconds including 58 native comparisons. Peak process RSS was 46,632 KiB.
The [two-seed test](transfer.json) added 1.731 CPU seconds including six
native comparisons. The [specialist follow-up](rescue.json) added 61.069
CPU seconds. Total incremental benchmark CPU was 169.529 seconds. Wall
intervals overlap. Per-offer times are nested. The totals exclude creating
the prior cache and native receipt, prior searches, development, regression
tests, proofs and CI. All standalone comparisons ran with an empty
environment, empty working directory and no input. No model, corpus or
history file is needed for extraction.

Run from the repository root on Linux x86-64 with Python 3.12, NumPy
2.3.5, zlib 1.4, GCC 14.2, GNU binutils and Lean 4.19. Use fresh private
directories. SEED and FORECAST are the pinned PR 126 ELF and its
72,089,984-byte forecast. STDOUT is its previously verified output.

```sh
python3 -m optimization.x86 applicability search INPUT FIRST
python3 -m optimization.x86 applicability search OTHER SECOND --memory FIRST/memory.json
python3 -m optimization.x86 applicability bench CALGARY OUT
python3 -m optimization.x86 applicability rescue CALGARY FOLLOWUP --seed SEED --forecast FORECAST --prior-stdout STDOUT
python3 -m research.shortest_x86.applicability.transfer transfer-results.json
python3 -m optimization.x86 applicability audit
python3 -m unittest research.shortest_x86.applicability.test_policy
```

# Learning from the final coded probability

Does an online correction downstream of the neural mixer justify its
reader cost? This opt-in experiment uses the PR 153 shared lookup and
the same lookup with vocabulary age crossed with use count. The latter
uses the outer recipe from recipe_proof key 87. There are no format or
default changes.

## Scope of the proof

FinalLoss.lean proves attainment for any inhabited domain with a natural
number cost. Validity and cost are supplied by the caller. This is not
a decision procedure. A two-expert example computes actual interval lengths
on 256 alternating bits. The expert's own best balanced-pair probability
requires 34 bytes after mixing. Optimizing the blend takes 33. The example
uses a Lean interval model and native_decide. No C++ equivalence is assumed
in the example.

The signed correction truncates toward zero. boundedStep proves the
absolute change fits in both distances to the endpoints, assuming the
coefficient cap. cannotRecover rules out the old trace's measured menu
against 569445 if the packed reader stays at or above 14399 bytes.
It makes no claim about a smaller reader or a different trace.

## Reproduction

Use Linux x86-64, GCC 14.2, Lean 4.19, the PR 99 private seed, the
14 originals and pinned signals as in ../suffix/README.md.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" final-loss
python3 "$cli" final-loss NEW_DIRECTORY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.final_loss.test_loss
lean -DwarningAsError=true research/shortest_x86/final_loss/FinalLoss.lean
lean -DwarningAsError=true research/shortest_x86/final_loss/Prices.lean
```

No arguments audits the receipts. A fresh run regenerates both forecast
streams and checks both digests before pricing. A different compiler may
produce different bytes or floating-point forecasts.

For each frozen stream, mask 1 covers file indices below 10, mask 2
covers the rest, and mask 3 uses independent states for both. The
uncorrected stream is (0,0). Policies 1,4,8,16,32 use the earlier
precision/window.h. Policies 73,76,79,137,140,143 use residual.h.
The high nibble is the bin index width and the low nibble is the
accumulator shift. Policy 79 uses 16 bins and a shift of 15. At each
decision the correction is proportional to p times (32767-p). After
observing y the bin accumulates 32768*y minus the corrected forecast.
The upstream model still learns from its original finalP. This is a
residual update, not differentiation through discrete arithmetic coding.

Each trace has 18,022,496 decisions. The 8,064 implied bits still update
the predictor. All remaining bits pass independent arithmetic readback.
Each control and every policy tied for the smallest stream on that
trace are implemented as complete candidates. Each uses two layouts. Packets
are rebuilt and checked at loader handoff. The exact executable winner
is checked separately. The price proofs concern the measurements listed
in results.json, conditional on the external compiler, coder and receipts.

## Calgary measurements

The 34 policies on each stream include the unmodified forecast. All
payload ties at the minimum were linked. No claim is made that the
remaining policies would have larger ELF files. The table gives the
better of two complete layouts. All images include 61,369 fixed bytes
(37,467 seismic, 4,573 breaks, 18,249 picture, 1,080 framing and loader)
plus packed code and seismic header, plus main.

| Base | Mask | Policy | Main | Packed | Total |
|---|---:|---:|---:|---:|---:|
| shared | 0 | 0 | 493731 | 14399 | 569499 |
| shared | 1 | 79 | 493729 | 14530 | 569628 |
| shared | 3 | 79 | 493729 | 14601 | 569699 |
| cross | 0 | 0 | 493661 | 14415 | 569445 |
| cross | 1 | 79 or 140 | 493659 | 14536 | 569564 |
| cross | 3 | 79 or 140 | 493659 | 14587 | 569615 |

The two cross corrections with mask 1 produce distinct binaries of equal
size. Each costs 121 extra packed bytes to save two stream bytes. The
proof gives a 14,416-byte ceiling for a strict improvement with this
stream. No new decoder is selected.

The CPU ledger includes the fresh cross forecast, two complete pricing
runs and an earlier cross pass before adding the ties. Pair and setup
times are included in pricing. Shared reused its pinned PR 153 forecast.
The audit binds the reproduced winner to the archived exact standalone
receipt in recipe_proof by SHA-256. It separates that receipt's CPU from
the new search. A fresh CLI rebuild regenerates both forecasts and runs
the winning executable. Development (including an interrupted compile
after a field name collision), prior exploratory screens, seed, teacher,
tests, Lean and CI are excluded. No executable or corpus is published.

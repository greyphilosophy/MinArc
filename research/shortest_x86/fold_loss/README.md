# Folding PR 171 into the neural mixer

This opt-in standalone x86-64 experiment keeps the existing default.
The cheapest exact implementation saves 27 bytes against the 569,564-byte
PR 171 corrected reader. It still loses 92 bytes against the 569,445-byte
uncorrected control.

## Reproduction

From the root on Linux x86-64 with GCC 14.2, Lean 4.19 and Python 3.12,
use the PR 99 seed, manifest-checked Calgary and the pinned teacher signals
described in ../suffix/README.md. Use an empty, private output location.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" fold-loss
python3 "$cli" fold-loss NEW_DIRECTORY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.fold_loss.test_fold
lean -DwarningAsError=true research/shortest_x86/fold_loss/Fold.lean
lean -DwarningAsError=true research/shortest_x86/fold_loss/Prices.lean
```

The no-argument command checks public receipts. A full run captures four
upstream float features per decision (288,359,936 temporary bytes), checks
the baseline forecast SHA-256 from PR 171 and recomputes every mixer
update for every plan. Only the host probe uses the feature cache. Its
inputs depend on decoded history and teacher features, with no path from
the modified mixer weights back into the upstream heads. The unmodified
cached probe must match the entire uncached forecast digest. The private
cache, side data, executables and originals are excluded from the repo.

The 524,288-decision screen did not eliminate any model. Each full trace
covers 18,022,496 decisions, including 8,064 inferred bits used for
learning. The arithmetic reader replays every coded decision. Each
generated image includes its own upstream heads. Both layouts pass inner
handoff checks with recipe 87. Only the least complete image is selected
for standalone comparison with all 14 manifest files.

## Measurements

Lower layout price in bytes. Fixed charge 61,369 includes 37,467 seismic
sample bytes, 4,573 break bytes, 18,249 picture bytes and 1,080 loader
and framing bytes. Packed covers the compressed decoder, model constants
and seismic header. No new transmitted weights, choices or training data.

| Plan | Main | Packed | Total | Change |
|---|---:|---:|---:|---:|
| control | 493661 | 14415 | 569445 | 0 |
| exact16 | 493659 | 14512 | 569540 | +95 |
| exact256 | 493659 | 14509 | 569537 | +92 |
| final | 493798 | 14410 | 569577 | +132 |
| quantized | 493798 | 14403 | 569570 | +125 |
| half | 493676 | 14431 | 569476 | +31 |
| bin | 493691 | 14445 | 569505 | +60 |
| bin-final | 493770 | 14433 | 569572 | +127 |
| intercept | 493908 | 14413 | 569690 | +245 |
| slow | 493773 | 14413 | 569555 | +110 |
| fast | 494089 | 14403 | 569861 | +416 |
| quant-head | 493661 | 14434 | 569464 | +19 |

The exact versions specialize mask 1, policies 79 and 140. Their signed
32-bit accumulators reside inside Expert and use 64 or 1,024 bytes before
pointer, last forecast and alignment. PR 171 used a 2,048-byte array.
Both folds were checked against the original residual.h for every
forecast, file tag and outcome. These checks use the frozen control as
input to the reference, including positions skipped by the coder.

The other nine plans intentionally change learning. Final shares the
last probability residual across both layers and removes the redundant
first odds conversion. Quantized first rounds down to the emitted grid.
Half averages intermediate and final probabilities in the base update.
Bin replaces the recent error index with an intermediate probability
bucket. Bin-final also shares the residual. Intercept feeds one constant
into the output layer, slow and fast change its step by a factor of two,
all three starting at final. Quant-head quantizes just the output update.
They have no independent residual table. Bin had the best prefix loss but
added 30 main bytes on full Calgary.

Fold.lean proves index and accumulator bounds, preservation of forecasts
under projection onto reachable cells given the same evaluator, and an
exact integer residual identity. The cap is applied after adding the
observed bit scaled by 32,768 and subtracting the corrected forecast.
PR 171's boundedStep covers the wide intermediate correction. Float
updates and native code are tested externally. Prices.lean proves the
attained minimum over the 24 recorded complete prices only.

## Cost accounting

Capture used 383.774 CPU seconds, screening 23.183, pricing batches
300.331 and 303.923. The two batches ran concurrently. Metered search
total 1,011.211 CPU seconds before standalone replay. Setup, compilation,
arithmetic encoding and readback, both links, repacking, handoff and
exact forecast checks are included. Pair and setup times are nested in
the batch charge. Excluded costs are inherited seed and teacher generation,
development, regression tests, Lean and CI.

The freshly rebuilt control reproduced all 3,141,622 bytes in an empty
directory with an empty environment and closed input via /dev/null.
Its first attempt ended with signal 9 before output (1,127.844 CPU s).
The retry used 1,354.359 CPU seconds, 1,450.035 wall seconds and peak
child RSS 777,884 KiB. Search plus both attempts cost 3,493.413 CPU
seconds before rounding. The extra field records the failed attempt
separately from the successful native receipt. Both used the same ELF.

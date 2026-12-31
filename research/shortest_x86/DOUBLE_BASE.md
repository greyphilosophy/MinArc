# Counting terms and counting bits

[“On the minimal Hamming weight of a multi-base representation”](https://arxiv.org/abs/1808.06330)
motivates this experiment. The log n / log log n scale concerns the
number of summands. Exponent addresses also cost bits. For example,
among 0 through 63, two nonnegative terms with bases 2 and 3 (allowing
zero) miss exactly 23, 46, 47, 53 and 61. Three suffice. DoubleBase.lean
checks this finite observation. The reader tests up to two terms.

## Frozen teacher

This opt-in search wraps the final prediction of the two-strong suffix
reader. Its internal learning is unchanged. Use the 570198-byte executable
and its pinned 18022496-row forecast from the recurrence search. The
569579-byte cross4096 model is a separate unchanged fallback. No forecasts
from that stronger model were used to fit these corrections.

Fold p and 32767-p together, complementing the target on the high side.
The ideal Bernoulli probability is (p+0.5)/32768. Split the folded values
into 32 equal bins and leave the extreme bin unchanged. Each of the 31
other bins takes a signed integer offset of magnitude at most 63.
For each magnitude store the binary exponent plus one in the low nibble,
the second exponent in two bits, then sign and continuation flags.
A zero byte represents zero. Magnitudes can sum two products of powers.
Plan digits give the second base (2 means binary only), precision policy
(1 single, 2 optional second term priced at eight bits, 3 optional second
term free during fitting) and number of modulo-256 differences (0 to 2).
All terms and inverse differences live inside the packed reader.

The screen refits on 524288 decisions and on the full cached trace.
Negative loss changes favor the proposal. All plans advance regardless of
screen results. Fitting includes 8064 inferred updates. Final coding and
likelihood bounds exclude them. This is in-sample tuning on solid Calgary,
with no held-out claims.

## Bounds and results

On identical events the log likelihood ratio is the change in empirical
KL cost in bits, with positive gain favoring the candidate. The checker
rounds positive dyadic products upward during exponentiation by squaring.
It also relaxes each adjustable bin to any real offset in [-63,63].
The second derivative of its natural log likelihood is a sum of
nonpositive terms of the form -count / (shifted mass)^2. A tangent at any
chosen integer anchor therefore bounds the function above. Enclose the
slope with outward integer rounding in units of 2^-50 and take the larger
endpoint gain in each bin. Convert nonnegative slack to bits using
1/ln(2) < 3/2. Floating point only chooses the anchor for this bound.

The anchor saves at most 22 ideal bits and the rounded tangent slack adds
at most two. Even arbitrary real offsets here save **at most 24 ideal
bits**. This does not bound the byte rounding of the actual coder.
DoubleBase.lean proves the arithmetic implications, including the tangent
step given its supporting-line hypothesis. Calculus, trace extraction,
counts, the compiler and execution remain outside that proof.

| Fitting policy | Best ELF bytes | Main bytes | Packed bytes |
|---|---:|---:|---:|
| Control | 570198 | 495559 | 13270 |
| Binary only | 570303 | 495557 | 13377 |
| 2 and 3, single or priced | 570317 | 495557 | 13391 |
| 2 and 5, single or priced | 570314 | 495557 | 13388 |
| 2 and 3, unpenalized | 570342 | 495557 | 13416 |
| 2 and 5, unpenalized | 570336 | 495557 | 13410 |
| Unchanged fallback | 569579 | 493761 | 14449 |

All totals add 61369 fixed bytes using the recurrence accounting
(42267 + 18253 + 849). The packed figure includes the net cost of the
table, code and layout. No external selector or cache is needed for replay.
The unpenalized tables used 57 and 56 bytes compared with 32 priced.
Neither differencing depth won. DoublePrices.lean checks the minimum
over 24 layout rows and the fallback. Several rows emit identical images.
These prices certify a measured menu, not all possible tables or programs.

## Reproduction

Run from the repository root with Python, NumPy, GNU C++ and the
recurrence build dependencies on x86-64 Linux. Use fresh private output
directories. The optional fallback is hash checked. Without it each run
retains the local winner. The original input hashes are in research/calgary.sha256.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" double-base priced "$CONTROL" "$FORECAST" --fallback "$FALLBACK"
python3 "$cli" double-base free "$CONTROL" "$FORECAST" --fallback "$FALLBACK" --free
python3 -m unittest research.shortest_x86.test_double_base
python3 research/shortest_x86/double_audit.py
lean -DwarningAsError=true research/shortest_x86/DoubleBase.lean
lean -DwarningAsError=true research/shortest_x86/DoublePrices.lean
```

The two branches share a baseline. Both compile a differential check
over all 32768 forecasts per proposal, round-trip the coded decisions,
verify the inner handoff and relink both layouts. Only the winning
standalone image is designated for native replay. See vocabulary/native.json
and recurrence/evidence/native.json for prior exact replays of both
unchanged controls.

## Costs

GNU C++ 14.2.0 on Linux x86-64. Two concurrent searches, each with
serial recoding and linking. Costs in double_evidence/*_run.json include
the certificate, setup, screen, compilation, recodes, handoffs, both layouts
and fallback selection. The price and bound timings are nested in those
totals. Shell timings below include interpreter startup.

| Batch | CPU seconds | Wall seconds | Parent / max child RSS KiB |
|---|---:|---:|---:|
| Priced | 131.738 | 298.249 | 187128 / 187128 |
| Free during fitting | 93.054 | 209.525 | 187092 / 187092 |

Both runs reproduce all first-pass executable hashes. First-pass price
receipts accounted for another 133.822 and 84.320 CPU seconds before
summary serialization failed on NumPy integers. The code converts them
to ordinary integers and includes a regression test. No aggregate wall
time is inferred from overlapping runs. Historical teacher training,
cache creation, development, exploratory diagnostics, tests and CI are
outside these benchmark timings. Forecast hashes bind the cached inputs.

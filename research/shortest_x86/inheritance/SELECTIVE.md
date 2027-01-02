# Selective forgetting in the transformed Calgary reader

The optimizer compares carry with four causal policies on the single-bank
champion. For each of the 16 output corrections it accumulates
`(observed - finalP) * hidden[i] * weight[i]` before the usual weight
update. This uses the existing forward pass. A negative sum suggests that
the coordinate worked against the observed bits over the last interval.
It cannot tell us whether the coordinate will help on the next document.

Before predicting the first bit of a new document, clear negative
coordinates (harm), halve them (soft), or clear them only if at least
nine scores are negative (majority). Window also tests the majority rule
after each 65,536 decisions within a document. Restart the evidence and
clock at every check, even when the weights carry. This partitions the
stream separately for each coordinate. Other learned state carries.
The reader computes the same masks from decoded history, so no mask or
boundary stream is needed. The added counters and scores occupy 68 bytes
of state (72 for window) before alignment. Code is charged inside the ELF.

The transformed teacher fixes traversal order. The 18,022,496 decisions
cover book1, book2, paper1, paper2, news, bib, trans, progc, progl, progp,
obj1 and obj2, including 8,064 implied decisions. Geo and pic retain
their dedicated paths. The separate raw corpus experiment explores order.

## Reproduction

Follow [the inheritance setup](README.md) for inputs and toolchain.
Use a fresh OUT directory. Only bench needs the private inputs.

```sh
python3 -m optimization.x86 selective audit
python3 -m unittest research.shortest_x86.inheritance.test_selective
python3 -m optimization.x86 selective bench OUT SEED CALGARY SIGNALS
```

The audit regenerates the Lean table from pinned measurements, checks
forecast and reader identities, reconciles file losses with group totals,
and validates native receipts. Bench rebuilds the four variants, reuses
the pinned control prices, checks arithmetic streams and repeats standalone
recovery for the control and cheapest modified reader.

Selective.lean proves properties of the abstract score-based decisions,
including optimality of hard selection for a signed linear proxy over
keep, half and zero. SelectivePrices.lean proves attainment and minimality
over five policies × two layouts × two keys. Measurements are inputs to
the proof. Neither floating-point equivalence nor optimality over other
partitions, orders or models follows.

## Full Calgary results

| Policy | Main | Packed | ELF bytes | Change |
|---|---:|---:|---:|---:|
| Carry | 493002 | 14768 | 569139 | 0 |
| Clear negative | 493023 | 14802 | 569194 | +55 |
| Strict majority | 493020 | 14843 | 569232 | +93 |
| Halve negative | 493007 | 14822 | 569198 | +59 |
| Window majority | 493088 | 14862 | 569319 | +180 |

Each row uses its cheapest layout and key. Packed includes the reader
and 4,800 geo bytes. Add 37,467 remaining geo, 4,573 side, 18,249 raster
and 1,080 framing bytes to main and packed for every ELF. All four
policies also lost on main alone. Clearing negatives saved 2.68 ideal
bytes on trans but cost 7.53 on progl. These are fractional loss
differences, not separately removable bytes. The instrumented window
probe matched the uninstrumented forecast digest. It selected 1,016
coordinates at 97 of 281 checks. The production default stays unchanged.

The 569,194-byte ELF recovered all 3,141,622 bytes exactly with empty
environment, closed input and an otherwise empty directory (2,039.85 s
wall, 798,748 KiB reported child peak RSS). The fresh carry replay was
killed by signal 9. Its interrupted receipt is included. The successful
control receipt comes from native.json for the identical SHA-256.
Incremental CPU was 4,771.55 seconds across four forecasts and repacks,
arithmetic diagnostics, instrumented probe and both native attempts.
This excludes reused control work, shared seed and signal preparation,
development, tests, Lean and CI. No executables are published.

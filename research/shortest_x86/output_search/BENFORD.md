# Benford base search

These opt-in experiments leave existing archives, defaults and the incumbent
unchanged. A change of log base cancels from normalized log differences.
Here the radix changes **bucket boundaries**. For positive rank n in [a,b)
we give its bucket equal prior mass and assign the conditional probability
log(1+1/n)/log(b/a). The uppermost bucket is truncated to the legal support.
A complete bucket has Benford leading digits. Equal bucket mass is a separate
modeling assumption. The exponent is charged through this mass.

## Reproduction

Run from the repo root with Linux x86-64, GCC 14.2 and Lean 4.19.
Use new output directories. INPUT is the concatenated target in manifest
order. TRACE is the unmodified compact aug-shared.trace or a dash to rebuild.
FORECAST and WINNER are the pinned posterior files from
[the word retention search](../word_retention/README.md).

```sh
python3 -m optimization.x86 benford-ranks INPUT
python3 -m optimization.x86 output-benford INPUT TRACE OUT
python3 -m optimization.x86 neural-benford NEURAL_OUT FORECAST OUT/benford.json WINNER
cd research/shortest_x86/output_search
python3 -m unittest test_benford
lean -DwarningAsError=true Benford.lean
lean -DwarningAsError=true BenfordPrices.lean
```

The diagnostic ranks command evaluates six streams with bases 2 through 65,
four alternating radices and a data-derived first radix. It also prices an
ideal equal mixture over 64 fixed bases in log space. These are marginal
costs. They omit event locations, signs, the dictionary, model selection
and reader code. They cannot be added together or credited as archive savings.
On Calgary, cycling 2 and 256 for run lengths cost 7,060,227 ideal bits
versus 11,604,224 for the best fixed base in 2..65. The wider second radix
and isolation of length one both change the comparison. This does not
establish a benefit over all fixed radices or an adaptive run model.

The compact search tries eight fixed bases and a causal mixture of 2, 10
and 16. Each is crossed with raw or previous-byte XOR ranks (plus one),
and static or learned probabilities. A Q20 log approximation gives positive
integer leaf weights. Summing children builds the binary prefix tree.
Learning adds past counts with prior strength eight and halves large counts.
The main forecast has weight 63/64. The mixture updates bounded integer
weights after the outcome. It does not inherit the ideal likelihood bound.
An XOR prefix identifies the transformed node. Its next mask bit reverses
the children when set. The base learner always trains on the original bit
and forecast. No side tables or selection flags travel outside the ELF.

The two screen winners by log loss (fixed and mixture) and the control
are rebuilt and executed in empty directories. Every forecast digest must
agree with replay. The neural command transfers those two choices to the
posterior reader, applies a scaled 12-bit correction to its 15-bit output,
recodes the entire main stream and packs both layouts. It checks the
unmodified ELF byte for byte. Only the loader handoff is tested for the
larger neural variants. Their sizes are build measurements.

## Full Calgary

| Model | Compact ELF | Neural ELF, better layout |
|---|---:|---:|
| Unmodified | 698,472 | 569,445 |
| Learned base 10 | 705,102 | 576,155 |
| Learned mixture | 705,441 | 576,299 |

Both finalists used raw ranks. Base 10 beat base 31 by about half a bit
across the compact trace. The neural stream grew from 493,602 to 499,958
bytes in both cases. The respective packed readers added 354 and 498 bytes
over the 14,474-byte control. Fixed costs are 42,267 + 849 + 18,253 bytes.
The receipts include build and replay timings. Cached inputs exclude their
original generation cost. No held-out generalization claim is implied.

Benford.lean proves integer CDF telescoping, common-scale invariance,
posterior mass addition, child swapping, blend bounds and the likelihood
form of ideal mixture regret. BenfordPrices.lean checks recorded totals
and minima across three compact builds and six neural builds. The tests
regenerate those statements from JSON. The proofs assume the measurements,
and do not verify the compiler, logarithm approximation or executable
semantics. No global optimality follows from the shortlist.

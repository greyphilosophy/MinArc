# Stored knowledge, generators and residuals

[Knowledge.lean](Knowledge.lean) gives a cost model and proves its connection to V1. We fix the interpreter and external program boundary. A recipe specifies an optional literal seed, V1 instruction frames that transform it, and a residual prefix prepended to the result.

| Component | V1 charge |
|---|---|
| Stored S | Seed bytes |
| Generator G | Instructions and immediate operands, including constants |
| Residual R | One data byte per prepended correction |
| Framing F | One byte when a literal seed is present, plus one prepend opcode per correction |

The cost is S + G + R + F. The generated vector itself takes no additional space in the program. This convention covers every V1 description. The prefix mechanism is one way to expose corrections. It does not model every alternative residual coder, and the decomposition need not be unique.

## What the theorems establish

- `exact_cost` proves that the bill equals the serialized byte count. `reconstruct` proves recovery of the residual prefix followed by the generated vector.
- `factor` splits every successful V1 program into instruction frames and an optional literal seed. Therefore `joint_minimum` proves that the cheapest valid recipe has exactly the V1 minimum length. This statement is about V1. It gives no optimum for the native compressor, the adaptive extension or arbitrary computer programs.
- `exchange` proves that a replacement saves bytes exactly when savings in storage and residual exceed the added generator and framing costs. The differences are signed. To use this as a compression rule, both descriptions must recover the same target with the same available dependencies.
- `dominated` permits pruning when all four costs are no higher. For a subexpression, require interchangeable state and identical future opportunities. Different live tables or paid dependencies can invalidate a local comparison.
- `sharing_flip` characterizes a reversal at fixed sites. A generator loses alone and wins when shared exactly when gross savings exceed its unique cost by a positive amount smaller than the shared cost. `reuse` gives the corresponding break-even law for repeated identical uses and a single setup cost. Both require additive charges with no uncounted padding.

## What fails

1. **Minimize each component separately.** Eight copies of 65 have a three-byte optimum. In [the tests](KnowledgeTests.lean), the run has zero seed, residual and framing, and the literal has zero generator cost. Summing independent minima gives zero, which cannot encode that target.
2. **Eliminating residuals saves bytes.** The same V1 prepend bytes can be classified as generator instructions. The theorem `absorb_spec` moves every residual into the generator while preserving the entire wire program. Consequently `zero_residual_optimum` gives an optimum labeled with zero residual for every input. No information disappeared.
3. **Minimize the arithmetic payload first.** The [historical feedback ledger](../evidence/historical-feedback.json) records a selected tree 1,198,784 bytes smaller than the original. Its payload grew by 53,294 bytes, yet the overall archive shrank by 1,145,490 bytes. Conversely the proposed tree saved another 79,661 bytes relative to the selected tree but produced a 293,928-byte larger archive.

In those three measured rows, combining independent minima gives 167,332,335 bytes, 132,955 below the best recorded total. This is a bound on that table only. The tree and residual need to work together. The gap is neither a guaranteed saving nor proof that no other tree can beat the table.

## Reproduce the search

Run `bash proofs/check-v1.sh` with Lean 4.19.0 and Python 3.11+. It builds the proofs, runs the concrete tests, and invokes [search_costs.py](search_costs.py). The script checks regional sums, compares every ordered pair in each matched group, and constructs Lean arithmetic witnesses for ledger totals and strict reversals. These checks do not re-run the historical encoders or certify the provenance of measurements.

With the compiled Lean modules on LEAN_PATH, run `python3 proofs/search_costs.py --extra records.json` for additional groups. Example input with synthetic values follows.

```json
{
  "groups": {
    "same input and decoder policy": {
      "baseline": [12, 0, 100, 2, 114],
      "trial": [5, 17, 95, 2, 119]
    }
  },
  "sharing": [[55, 70, 30]]
}
```

Rows give stored, generator, residual, framing and total in a single unit. Group only comparable costs. If a stream contains embedded metadata, either remove it before charging it separately or keep that cost bundled in the stream. Likewise a whole executable cost includes more than generator code. Sharing rows give gross savings, standalone cost and marginal cost. Compare these at fixed sites in the same unit, and do not add overlapping marginal savings.

[Joint optimization](JOINT.md) proves existence for shared dependencies and gives a strict saving with actual two-output V1 descriptions.

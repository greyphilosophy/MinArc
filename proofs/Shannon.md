# Exact finite Shannon costs

A cost with fields `top` and `bottom` represents log₂(top / bottom)
bits. Keep both integers until the final comparison. For example,
adding two costs multiplies their ratios. A model assigning an observed
outcome zero probability has infinite cost. Use positive totals and
positive cost numerators. The raw arithmetic structure permits 0/0,
which has no information-theoretic interpretation. The library works
directly in the ratio domain without a real logarithm implementation.

## What Lean checks

* `info`, `wholeBits`, `length_spec` and `rounded` give exact thresholds
  for the information in an event of mass w/t. For positive supported
  events the least integral length is at least the ideal cost and less
  than one bit above it. Never call `lengthBits` for zero weight.
* `kraft` bounds the sum of occupied slots for these rounded lengths.
  For an exact Kraft sum choose grid = 2^D with D at least the largest
  length. Smaller grids can truncate terms. This result does not
  construct a prefix tree or prove the general source coding theorem.
* A table holds observed counts nᵢ and integer model weights qᵢ. Use
  N = Σnᵢ > 0 and a positive model denominator d ≥ Σqᵢ. Costs are
  block totals. Divide their bit interpretation by N for averages.
  The three ratios are

      entropy         N^N / ∏ nᵢ^nᵢ
      cross-entropy   d^N / ∏ qᵢ^nᵢ
      KL divergence   (d^N ∏ nᵢ^nᵢ) / (N^N ∏ qᵢ^nᵢ)

  Zero counts contribute a factor of one. `decomposition` checks the
  cross-entropy identity. `gibbs` and `nonnegative` prove the lower
  bound via an integer AM-GM proof, clearing denominators and allowing
  unused model mass. The expanded ratio list is a proof witness.
* `chain` prices a route and its conditional member. For `mixture`
  each row represents one distinct latent route to the **same** event.
  Set priorTotal to the sum of the route weights and use a common
  conditional grid. `mixture_mass` checks the mass bound and `overlap`
  shows the marginal cost is at most any single route cost. Supply
  normalized conditional distributions across events and include each
  latent route once. The decoder must be able to compute the mixture.
* `pays` compares two block likelihoods on a common denominator. Use the
  same observed events on both sides. A candidate with a fourfold
  likelihood gain exactly covers two extra bits. The theorem requires
  equal observation counts. Event alignment is the caller's responsibility.

The ratios can grow very large. These proofs supply a specification for
optimizer comparisons. They do not replace the production entropy coder,
price the finite arithmetic interval, or establish a new executable size.
Charge all emitted metadata, selection, model, reader and framing bytes
before accepting an actual archive improvement.

Run the focused checks from the repository root with Lean 4.19.0.

```sh
build=$(mktemp -d)
LEAN_PATH="$build" lean -DwarningAsError=true -o "$build/Shannon.olean" proofs/Shannon.lean
LEAN_PATH="$build" lean -DwarningAsError=true proofs/ShannonTests.lean
```

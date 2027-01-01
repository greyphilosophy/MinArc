# Mathlib analytical proofs (`MinArcMath`)

This is an isolated Lean 4.19.0 Lake package pinned to Mathlib `v4.19.0` so the
rest of the repository's `Std`-only proofs and `test.yml` CI remain fast and
dependency-free.

## What is proved

[`MinArcMath/LogisticMixer.lean`](MinArcMath/LogisticMixer.lean) proves continuous
first- and second-order properties of binary logistic context mixing and Bernoulli
calibration (APM/SSE), complementing the repository's integer/discrete proofs
(`proofs/DecodedGradient.lean`, `proofs/LearningDynamics.lean`, `proofs/Mixer.lean`):

- **Sigmoid and logit:** `sigmoid_pos`, `sigmoid_lt_one`, `one_sub_sigmoid`,
  `sigmoid_logit`, `logit_sigmoid`, `hasDerivAt_sigmoid` (`σ(z)(1 - σ(z))`),
  `sigmoid_deriv_pos`, `sigmoid_deriv_le_quarter`, `sigmoid_strictMono`.
- **Logistic loss (ideal code length in nats):** `logLoss_eq_softplus`,
  exact first derivative `hasDerivAt_logLoss` (`σ(z) - y`), exact second derivative
  `hasDerivAt_logLoss_deriv` (`σ(z)(1 - σ(z))`), global convexity `logLoss_convexOn`,
  `1/4`-smoothness `logLoss_deriv_lipschitz`, quadratic upper bound
  `logLoss_taylor_upper`, and safe step-size descent `logLoss_descent_step`
  (`0 < η < 8`).
- **Multivariate logistic mixer (`z = ∑ wᵢ xᵢ`):** global convexity
  `mixer_convexOn`, directional gradient `hasDerivAt_mixer_line`, directional
  Hessian/Fisher quadratic form `hasDerivAt_mixer_line_second`, Cauchy–Schwarz
  upper bound `mixer_line_second_le`, safe gradient step `mixer_safe_step`
  (`0 < η ‖x‖² < 8`), and strict descent for any positive diagonal preconditioner
  `mixer_diagonal_newton_descent` (diagonal Fisher / Online Newton Step).
- **Bernoulli KL calibration gap (APM/SSE):** `expected_logLoss_decomp`,
  `klBern_nonneg`, `klBern_pos_of_ne`, `klBern_eq_zero_iff`, and
  `klBern_eq_logLoss_sub`.

## Scope

These theorems govern the continuous real-valued model class. They do **not**
bound the empirical compression size of a specific corpus, invent missing
context features, or certify C++ floating-point/fixed-point implementation details
(handled by the `Std`-only proofs and differential tests).

## Reproduce locally

```sh
cd proofs/mathlib
lake exe cache get
lake build
cd ../..
bash proofs/check_mathlib_axioms.sh
```

CI runs this in [`.github/workflows/mathlib.yml`](../../.github/workflows/mathlib.yml)
only when files under `proofs/mathlib/`, `proofs/check_mathlib_axioms.sh`, or the
workflow itself change (plus manual `workflow_dispatch`).

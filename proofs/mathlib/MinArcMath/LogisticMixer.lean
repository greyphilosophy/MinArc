import Mathlib.Analysis.SpecialFunctions.Log.Deriv
import Mathlib.Analysis.Convex.Deriv
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Algebra.Order.Chebyshev
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-!
# Analytical foundations for logistic context mixing and APM/SSE calibration

Formalizes in Lean 4 + Mathlib (no `sorry`, no `native_decide`):
1. Sigmoid and logit identities, bounds, exact derivative `σ'(z) = σ(z)(1 - σ(z)) ∈ (0, 1/4]`.
2. Binary cross-entropy (ideal code length in nats) in logit space:
   - exact first derivative `σ(z) - y` (gradient),
   - exact second derivative `σ(z)(1 - σ(z))` (Fisher / Hessian scalar),
   - global convexity on `ℝ`,
   - `1/4`-Lipschitz gradient (smoothness),
   - quadratic Taylor upper bound `logLoss y (z + δ) ≤ logLoss y z + (σ(z) - y) * δ + δ^2 / 8`,
   - safe gradient-descent step guarantee (`0 < η < 8`).
3. Multivariate logistic context mixer `z(w) = ∑ i, w i * x i`:
   - global convexity in `w`,
   - exact first and second directional derivatives (Hessian quadratic form),
   - Cauchy–Schwarz curvature ceiling `(1/4) * ‖x‖² * ‖u‖²`,
   - strict descent for sufficiently small step size `0 < η * ‖x‖² < 8`,
   - strict descent for any positive diagonal preconditioner (diagonal Fisher / Online Newton Step).
4. Bernoulli KL calibration gap (APM / SSE):
   - exact decomposition of expected cross-entropy into entropy + `D_KL(q ‖ p)`,
   - Gibbs inequality `D_KL(q ‖ p) ≥ 0` and strict positivity `D_KL(q ‖ p) > 0` whenever `q ≠ p`,
   - equivalence with excess logistic loss `logLoss q (logit p) - logLoss q (logit q)`.
-/

namespace MinArc.Math

open Real BigOperators

noncomputable def sigmoid (z : ℝ) : ℝ := 1 / (1 + Real.exp (-z))

noncomputable def logit (p : ℝ) : ℝ := Real.log (p / (1 - p))

noncomputable def logLoss (y z : ℝ) : ℝ :=
  -y * Real.log (sigmoid z) - (1 - y) * Real.log (1 - sigmoid z)

theorem sigmoid_pos (z : ℝ) : 0 < sigmoid z := by
  unfold sigmoid
  have h : 0 < 1 + Real.exp (-z) := by linarith [Real.exp_pos (-z)]
  exact div_pos one_pos h

theorem one_sub_sigmoid (z : ℝ) : 1 - sigmoid z = sigmoid (-z) := by
  unfold sigmoid
  rw [neg_neg]
  have h1 : 1 + Real.exp (-z) ≠ 0 := by linarith [Real.exp_pos (-z)]
  have h2 : 1 + Real.exp z ≠ 0 := by linarith [Real.exp_pos z]
  have hexp : Real.exp (-z) * Real.exp z = 1 := by
    rw [← Real.exp_add]; simp
  field_simp [h1, h2]
  nlinarith [hexp]

theorem sigmoid_lt_one (z : ℝ) : sigmoid z < 1 := by
  have h : 0 < 1 - sigmoid z := by
    rw [one_sub_sigmoid]
    exact sigmoid_pos (-z)
  linarith

theorem sigmoid_eq_exp_div (z : ℝ) : sigmoid z = Real.exp z / (1 + Real.exp z) := by
  unfold sigmoid
  have h1 : 1 + Real.exp (-z) ≠ 0 := by linarith [Real.exp_pos (-z)]
  have h2 : 1 + Real.exp z ≠ 0 := by linarith [Real.exp_pos z]
  have hexp : Real.exp (-z) * Real.exp z = 1 := by
    rw [← Real.exp_add]; simp
  field_simp [h1, h2]
  nlinarith [hexp]

theorem one_sub_sigmoid_eq (z : ℝ) : 1 - sigmoid z = 1 / (1 + Real.exp z) := by
  rw [one_sub_sigmoid, sigmoid, neg_neg]

theorem sigmoid_logit {p : ℝ} (hp0 : 0 < p) (hp1 : p < 1) : sigmoid (logit p) = p := by
  rw [sigmoid_eq_exp_div, logit, Real.exp_log (div_pos hp0 (by linarith))]
  have h1 : 1 - p ≠ 0 := by linarith
  field_simp [h1]

theorem logit_sigmoid (z : ℝ) : logit (sigmoid z) = z := by
  unfold logit
  rw [one_sub_sigmoid_eq, sigmoid_eq_exp_div]
  have h : 1 + Real.exp z ≠ 0 := by linarith [Real.exp_pos z]
  have hdiv : Real.exp z / (1 + Real.exp z) / (1 / (1 + Real.exp z)) = Real.exp z := by
    field_simp [h]
  rw [hdiv, Real.log_exp]

theorem hasDerivAt_sigmoid (z : ℝ) :
    HasDerivAt sigmoid (sigmoid z * (1 - sigmoid z)) z := by
  unfold sigmoid
  have hden : 1 + Real.exp (-z) ≠ 0 := by linarith [Real.exp_pos (-z)]
  have hneg : HasDerivAt (fun t : ℝ => -t) (-1) z := (hasDerivAt_id z).neg
  have hexp : HasDerivAt (fun t : ℝ => Real.exp (-t)) (Real.exp (-z) * (-1)) z :=
    (Real.hasDerivAt_exp (-z)).comp z hneg
  have hadd : HasDerivAt (fun t : ℝ => 1 + Real.exp (-t)) (Real.exp (-z) * (-1)) z := by
    simpa using hexp.const_add 1
  have hinv := (hasDerivAt_const z (1 : ℝ)).div hadd hden
  convert hinv using 1
  have hexp1 : Real.exp (-z) * Real.exp z = 1 := by
    rw [← Real.exp_add]; simp
  field_simp [hden]
  ring

theorem sigmoid_deriv_pos (z : ℝ) : 0 < sigmoid z * (1 - sigmoid z) := by
  exact mul_pos (sigmoid_pos z) (by linarith [sigmoid_lt_one z])

theorem sigmoid_deriv_le_quarter (z : ℝ) : sigmoid z * (1 - sigmoid z) ≤ 1 / 4 := by
  nlinarith [sq_nonneg (sigmoid z - 1 / 2)]

theorem sigmoid_strictMono : StrictMono sigmoid := by
  apply strictMono_of_deriv_pos
  intro z
  rw [(hasDerivAt_sigmoid z).deriv]
  exact sigmoid_deriv_pos z

theorem logLoss_eq_softplus (y z : ℝ) :
    logLoss y z = Real.log (1 + Real.exp z) - y * z := by
  unfold logLoss
  have hpos : 0 < 1 + Real.exp z := by linarith [Real.exp_pos z]
  rw [one_sub_sigmoid_eq, sigmoid_eq_exp_div]
  rw [Real.log_div (Real.exp_pos z).ne' hpos.ne', Real.log_exp]
  rw [Real.log_div one_ne_zero hpos.ne', Real.log_one]
  ring

theorem hasDerivAt_logLoss (y z : ℝ) :
    HasDerivAt (logLoss y) (sigmoid z - y) z := by
  have heq : logLoss y = fun t => Real.log (1 + Real.exp t) - y * t :=
    funext (logLoss_eq_softplus y)
  rw [heq]
  have hpos : 0 < 1 + Real.exp z := by linarith [Real.exp_pos z]
  have hinner : HasDerivAt (fun t : ℝ => 1 + Real.exp t) (Real.exp z) z := by
    simpa using (Real.hasDerivAt_exp z).const_add 1
  have hlog : HasDerivAt (fun t : ℝ => Real.log (1 + Real.exp t))
      (Real.exp z / (1 + Real.exp z)) z := by
    convert (Real.hasDerivAt_log hpos.ne').comp z hinner using 1
    ring
  have hlin : HasDerivAt (fun t : ℝ => y * t) y z := by
    simpa using (hasDerivAt_id z).const_mul y
  convert hlog.sub hlin using 1
  rw [sigmoid_eq_exp_div]

theorem hasDerivAt_logLoss_deriv (y z : ℝ) :
    HasDerivAt (fun t => sigmoid t - y) (sigmoid z * (1 - sigmoid z)) z := by
  simpa using (hasDerivAt_sigmoid z).sub_const y

theorem deriv_logLoss (y z : ℝ) : deriv (logLoss y) z = sigmoid z - y :=
  (hasDerivAt_logLoss y z).deriv

theorem deriv2_logLoss (y z : ℝ) :
    deriv (deriv (logLoss y)) z = sigmoid z * (1 - sigmoid z) := by
  have h : deriv (logLoss y) = fun t => sigmoid t - y := funext (deriv_logLoss y)
  rw [h, (hasDerivAt_logLoss_deriv y z).deriv]

theorem logLoss_convexOn (y : ℝ) : ConvexOn ℝ Set.univ (logLoss y) := by
  have hd : deriv (logLoss y) = fun t => sigmoid t - y := funext (deriv_logLoss y)
  apply convexOn_of_deriv2_nonneg convex_univ
  · exact (continuous_iff_continuousAt.mpr fun z =>
      (hasDerivAt_logLoss y z).differentiableAt.continuousAt).continuousOn
  · exact fun z _ => (hasDerivAt_logLoss y z).differentiableAt.differentiableWithinAt
  · rw [hd]
    exact fun z _ => (hasDerivAt_logLoss_deriv y z).differentiableAt.differentiableWithinAt
  · intro z _
    change 0 ≤ deriv (deriv (logLoss y)) z
    rw [deriv2_logLoss]
    exact (sigmoid_deriv_pos z).le

theorem logLoss_deriv_lipschitz (y z₁ z₂ : ℝ) :
    |(sigmoid z₁ - y) - (sigmoid z₂ - y)| ≤ (1 / 4 : ℝ) * |z₁ - z₂| := by
  have hlip := convex_univ.norm_image_sub_le_of_norm_hasDerivWithin_le
    (f := fun t => sigmoid t - y)
    (f' := fun t => sigmoid t * (1 - sigmoid t))
    (C := (1 / 4 : ℝ))
    (fun t _ => (hasDerivAt_logLoss_deriv y t).hasDerivWithinAt)
    (fun t _ => by
      rw [Real.norm_eq_abs, abs_of_pos (sigmoid_deriv_pos t)]
      exact sigmoid_deriv_le_quarter t)
    (Set.mem_univ z₂) (Set.mem_univ z₁)
  simpa [Real.norm_eq_abs] using hlip

theorem logLoss_taylor_upper (y z δ : ℝ) :
    logLoss y (z + δ) ≤ logLoss y z + (sigmoid z - y) * δ + δ ^ 2 / 8 := by
  let φ : ℝ → ℝ := fun t =>
    logLoss y (z + t) - logLoss y z - (sigmoid z - y) * t - t ^ 2 / 8
  have hφ0 : φ 0 = 0 := by simp [φ]
  have hφ_deriv : ∀ t, HasDerivAt φ ((sigmoid (z + t) - sigmoid z) - t / 4) t := by
    intro t
    have hcomp : HasDerivAt (fun s : ℝ => logLoss y (z + s)) (sigmoid (z + t) - y) t := by
      have hadd : HasDerivAt (fun s : ℝ => z + s) 1 t := by
        simpa using (hasDerivAt_id t).const_add z
      simpa using (hasDerivAt_logLoss y (z + t)).comp t hadd
    have hlin : HasDerivAt (fun s : ℝ => (sigmoid z - y) * s) (sigmoid z - y) t := by
      simpa using (hasDerivAt_id t).const_mul (sigmoid z - y)
    have hquad : HasDerivAt (fun s : ℝ => s ^ 2 / 8) (t / 4) t := by
      have hsq : HasDerivAt (fun s : ℝ => s ^ 2) (2 * t) t := by
        simpa [pow_one] using hasDerivAt_pow 2 t
      convert hsq.div_const 8 using 1
      ring
    convert (hcomp.sub_const (logLoss y z)).sub hlin |>.sub hquad using 1
    ring
  have hbound : φ δ ≤ 0 := by
    rcases le_or_gt 0 δ with hδ | hδ
    · have hanti : AntitoneOn φ (Set.Ici 0) := by
        apply antitoneOn_of_deriv_nonpos (convex_Ici 0)
        · exact (continuous_iff_continuousAt.mpr fun t =>
            (hφ_deriv t).differentiableAt.continuousAt).continuousOn
        · exact fun t _ => (hφ_deriv t).differentiableAt.differentiableWithinAt
        · intro t ht
          have ht0 : 0 ≤ t := le_of_lt (by simpa using ht)
          rw [(hφ_deriv t).deriv]
          have hlip := logLoss_deriv_lipschitz y (z + t) z
          have habs : |sigmoid (z + t) - sigmoid z| ≤ (1 / 4 : ℝ) * t := by
            have h1 : (sigmoid (z + t) - y) - (sigmoid z - y) = sigmoid (z + t) - sigmoid z := by ring
            rw [h1, add_sub_cancel_left, abs_of_nonneg ht0] at hlip
            exact hlip
          linarith [(abs_le.mp habs).2]
      calc φ δ ≤ φ 0 := hanti (Set.left_mem_Ici) hδ hδ
        _ = 0 := hφ0
    · have hmono : MonotoneOn φ (Set.Iic 0) := by
        apply monotoneOn_of_deriv_nonneg (convex_Iic 0)
        · exact (continuous_iff_continuousAt.mpr fun t =>
            (hφ_deriv t).differentiableAt.continuousAt).continuousOn
        · exact fun t _ => (hφ_deriv t).differentiableAt.differentiableWithinAt
        · intro t ht
          have ht0 : t ≤ 0 := le_of_lt (by simpa using ht)
          rw [(hφ_deriv t).deriv]
          have hlip := logLoss_deriv_lipschitz y (z + t) z
          have habs : |sigmoid (z + t) - sigmoid z| ≤ (1 / 4 : ℝ) * (-t) := by
            have h1 : (sigmoid (z + t) - y) - (sigmoid z - y) = sigmoid (z + t) - sigmoid z := by ring
            rw [h1, add_sub_cancel_left, abs_of_nonpos ht0] at hlip
            exact hlip
          linarith [(abs_le.mp habs).1]
      calc φ δ ≤ φ 0 := hmono (le_of_lt hδ) Set.right_mem_Iic (le_of_lt hδ)
        _ = 0 := hφ0
  dsimp only [φ] at hbound
  linarith

theorem logLoss_descent_step (y z η : ℝ) (hη0 : 0 < η) (hη8 : η < 8)
    (hg : sigmoid z - y ≠ 0) :
    logLoss y (z - η * (sigmoid z - y)) < logLoss y z := by
  let g := sigmoid z - y
  have hup := logLoss_taylor_upper y z (-η * g)
  have hsq : 0 < g ^ 2 := sq_pos_of_ne_zero hg
  have hstep : g * (-η * g) + (-η * g) ^ 2 / 8 < 0 := by
    have : g * (-η * g) + (-η * g) ^ 2 / 8 = -(η * (1 - η / 8) * g ^ 2) := by ring
    rw [this]
    have hcoeff : 0 < η * (1 - η / 8) := mul_pos hη0 (by linarith)
    linarith [mul_pos hcoeff hsq]
  have hz : z - η * g = z + (-η * g) := by ring
  rw [hz]
  linarith

section Multivariate

variable {M : ℕ}

def dot (w x : Fin M → ℝ) : ℝ := ∑ i, w i * x i

def normSq (x : Fin M → ℝ) : ℝ := ∑ i, x i ^ 2

noncomputable def mixerLoss (y : ℝ) (x w : Fin M → ℝ) : ℝ := logLoss y (dot w x)

theorem dot_add (w u x : Fin M → ℝ) :
    dot (fun i => w i + u i) x = dot w x + dot u x := by
  simp only [dot, add_mul, Finset.sum_add_distrib]

theorem dot_smul (t : ℝ) (w x : Fin M → ℝ) :
    dot (fun i => t * w i) x = t * dot w x := by
  simp only [dot, mul_assoc, Finset.mul_sum]

theorem dot_line (w u x : Fin M → ℝ) (t : ℝ) :
    dot (fun i => w i + t * u i) x = dot w x + t * dot u x := by
  rw [dot_add, dot_smul]

theorem mixer_convexOn (y : ℝ) (x : Fin M → ℝ) : ConvexOn ℝ Set.univ (mixerLoss y x) := by
  refine ⟨convex_univ, ?_⟩
  intro w₁ _ w₂ _ a b ha hb hab
  have hlin : dot (a • w₁ + b • w₂) x = a * dot w₁ x + b * dot w₂ x := by
    simp only [dot, Pi.add_apply, Pi.smul_apply, smul_eq_mul, add_mul, mul_assoc,
      Finset.sum_add_distrib, Finset.mul_sum]
  change logLoss y (dot (a • w₁ + b • w₂) x) ≤ a * logLoss y (dot w₁ x) + b * logLoss y (dot w₂ x)
  rw [hlin]
  exact (logLoss_convexOn y).2 (Set.mem_univ _) (Set.mem_univ _) ha hb hab

theorem hasDerivAt_mixer_line (y : ℝ) (x w u : Fin M → ℝ) (t : ℝ) :
    HasDerivAt (fun s : ℝ => mixerLoss y x (fun i => w i + s * u i))
      ((sigmoid (dot (fun i => w i + t * u i) x) - y) * dot u x) t := by
  have heq : (fun s : ℝ => mixerLoss y x (fun i => w i + s * u i)) =
      fun s => logLoss y (dot w x + s * dot u x) := by
    funext s; simp only [mixerLoss, dot_line]
  rw [heq, dot_line]
  have haff : HasDerivAt (fun s : ℝ => dot w x + s * dot u x) (dot u x) t := by
    simpa using ((hasDerivAt_id t).mul_const (dot u x)).const_add (dot w x)
  exact (hasDerivAt_logLoss y (dot w x + t * dot u x)).comp t haff

theorem hasDerivAt_mixer_line_second (y : ℝ) (x w u : Fin M → ℝ) (t : ℝ) :
    HasDerivAt
      (fun s : ℝ => (sigmoid (dot (fun i => w i + s * u i) x) - y) * dot u x)
      (sigmoid (dot (fun i => w i + t * u i) x) *
        (1 - sigmoid (dot (fun i => w i + t * u i) x)) * (dot u x) ^ 2) t := by
  have heq : (fun s : ℝ => (sigmoid (dot (fun i => w i + s * u i) x) - y) * dot u x) =
      fun s => (sigmoid (dot w x + s * dot u x) - y) * dot u x := by
    funext s; simp only [dot_line]
  rw [heq, dot_line]
  have haff : HasDerivAt (fun s : ℝ => dot w x + s * dot u x) (dot u x) t := by
    simpa using ((hasDerivAt_id t).mul_const (dot u x)).const_add (dot w x)
  have hd := (hasDerivAt_logLoss_deriv y (dot w x + t * dot u x)).comp t haff
  convert hd.mul_const (dot u x) using 1
  ring

theorem mixer_line_second_nonneg (x w u : Fin M → ℝ) :
    0 ≤ sigmoid (dot w x) * (1 - sigmoid (dot w x)) * (dot u x) ^ 2 := by
  exact mul_nonneg (sigmoid_deriv_pos (dot w x)).le (sq_nonneg _)

theorem mixer_line_second_le (x w u : Fin M → ℝ) :
    sigmoid (dot w x) * (1 - sigmoid (dot w x)) * (dot u x) ^ 2 ≤
      (1 / 4 : ℝ) * normSq x * normSq u := by
  have hcs : (dot u x) ^ 2 ≤ normSq u * normSq x := by
    simpa [dot, normSq] using
      Finset.sum_mul_sq_le_sq_mul_sq (Finset.univ : Finset (Fin M)) u x
  have hsig : sigmoid (dot w x) * (1 - sigmoid (dot w x)) ≤ 1 / 4 :=
    sigmoid_deriv_le_quarter (dot w x)
  have hnn : 0 ≤ (dot u x) ^ 2 := sq_nonneg _
  have h1 : sigmoid (dot w x) * (1 - sigmoid (dot w x)) * (dot u x) ^ 2 ≤
      (1 / 4 : ℝ) * (dot u x) ^ 2 := mul_le_mul_of_nonneg_right hsig hnn
  have h2 : (1 / 4 : ℝ) * (dot u x) ^ 2 ≤ (1 / 4 : ℝ) * (normSq u * normSq x) :=
    mul_le_mul_of_nonneg_left hcs (by norm_num)
  linarith

theorem mixer_safe_step (y η : ℝ) (x w : Fin M → ℝ)
    (hη0 : 0 < η) (hx : 0 < normSq x) (hη : η * normSq x < 8)
    (hg : sigmoid (dot w x) - y ≠ 0) :
    mixerLoss y x (fun i => w i - η * ((sigmoid (dot w x) - y) * x i)) <
      mixerLoss y x w := by
  let g := sigmoid (dot w x) - y
  have hdot : dot (fun i => w i - η * (g * x i)) x = dot w x - (η * normSq x) * g := by
    simp only [dot, normSq, sub_mul, Finset.sum_sub_distrib, Finset.mul_sum, Finset.sum_mul]
    congr 1
    apply Finset.sum_congr rfl
    intro i _
    ring
  change logLoss y (dot (fun i => w i - η * (g * x i)) x) < logLoss y (dot w x)
  rw [hdot]
  exact logLoss_descent_step y (dot w x) (η * normSq x) (mul_pos hη0 hx) hη hg

/-- Any positive diagonal preconditioner `d` (such as diagonal Fisher / Online Newton Step)
produces a strictly negative directional derivative whenever the gradient is nonzero. -/
theorem mixer_diagonal_newton_descent (y : ℝ) (x w d : Fin M → ℝ)
    (hd : ∀ i, 0 < d i)
    (hg : sigmoid (dot w x) - y ≠ 0)
    (hx : ∃ i, x i ≠ 0) :
    let u : Fin M → ℝ := fun i => -((sigmoid (dot w x) - y) * x i) / d i
    (sigmoid (dot w x) - y) * dot u x < 0 := by
  intro u
  let g := sigmoid (dot w x) - y
  have hterm : ∀ i, g * (u i * x i) = -(g ^ 2 * x i ^ 2 / d i) := by
    intro i
    dsimp only [u, g]
    ring
  have hsum : g * dot u x = -∑ i, g ^ 2 * x i ^ 2 / d i := by
    simp only [dot, Finset.mul_sum]
    rw [← Finset.sum_neg_distrib]
    apply Finset.sum_congr rfl
    intro i _
    exact hterm i
  rw [hsum]
  obtain ⟨i₀, hi₀⟩ := hx
  have hpos_i : 0 < g ^ 2 * x i₀ ^ 2 / d i₀ :=
    div_pos (mul_pos (sq_pos_of_ne_zero hg) (sq_pos_of_ne_zero hi₀)) (hd i₀)
  have hsum_pos : 0 < ∑ i, g ^ 2 * x i ^ 2 / d i :=
    Finset.sum_pos' (fun i _ => div_nonneg (mul_nonneg (sq_nonneg _) (sq_nonneg _)) (hd i).le)
      ⟨i₀, Finset.mem_univ i₀, hpos_i⟩
  linarith

end Multivariate

noncomputable def bernEntropy (q : ℝ) : ℝ :=
  -q * Real.log q - (1 - q) * Real.log (1 - q)

noncomputable def klBern (q p : ℝ) : ℝ :=
  q * Real.log (q / p) + (1 - q) * Real.log ((1 - q) / (1 - p))

theorem expected_logLoss_decomp {q p : ℝ} (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1) :
    q * (-Real.log p) + (1 - q) * (-Real.log (1 - p)) = bernEntropy q + klBern q p := by
  unfold bernEntropy klBern
  rw [Real.log_div hq0.ne' hp0.ne',
      Real.log_div (by linarith : 1 - q ≠ 0) (by linarith : 1 - p ≠ 0)]
  ring

theorem klBern_nonneg {q p : ℝ} (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1) :
    0 ≤ klBern q p := by
  have h1 : Real.log (p / q) ≤ p / q - 1 := Real.log_le_sub_one_of_pos (div_pos hp0 hq0)
  have h2 : Real.log ((1 - p) / (1 - q)) ≤ (1 - p) / (1 - q) - 1 :=
    Real.log_le_sub_one_of_pos (div_pos (by linarith) (by linarith))
  have hneg1 : Real.log (q / p) = -Real.log (p / q) := by
    rw [Real.log_div hq0.ne' hp0.ne', Real.log_div hp0.ne' hq0.ne']; ring
  have hneg2 : Real.log ((1 - q) / (1 - p)) = -Real.log ((1 - p) / (1 - q)) := by
    rw [Real.log_div (by linarith : 1 - q ≠ 0) (by linarith : 1 - p ≠ 0),
        Real.log_div (by linarith : 1 - p ≠ 0) (by linarith : 1 - q ≠ 0)]; ring
  unfold klBern
  rw [hneg1, hneg2]
  have hm1 : q * Real.log (p / q) ≤ q * (p / q - 1) := mul_le_mul_of_nonneg_left h1 hq0.le
  have hm2 : (1 - q) * Real.log ((1 - p) / (1 - q)) ≤ (1 - q) * ((1 - p) / (1 - q) - 1) :=
    mul_le_mul_of_nonneg_left h2 (by linarith)
  have hsum : q * (p / q - 1) + (1 - q) * ((1 - p) / (1 - q) - 1) = 0 := by
    field_simp [hq0.ne', (by linarith : 1 - q ≠ 0)]
  linarith

theorem klBern_pos_of_ne {q p : ℝ} (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1) (hne : q ≠ p) :
    0 < klBern q p := by
  have hne1 : p / q ≠ 1 := by
    intro h
    apply hne
    have : p = q := by field_simp [hq0.ne'] at h; linarith
    exact this.symm
  have h1 : Real.log (p / q) < p / q - 1 :=
    Real.log_lt_sub_one_of_pos (div_pos hp0 hq0) hne1
  have h2 : Real.log ((1 - p) / (1 - q)) ≤ (1 - p) / (1 - q) - 1 :=
    Real.log_le_sub_one_of_pos (div_pos (by linarith) (by linarith))
  have hneg1 : Real.log (q / p) = -Real.log (p / q) := by
    rw [Real.log_div hq0.ne' hp0.ne', Real.log_div hp0.ne' hq0.ne']; ring
  have hneg2 : Real.log ((1 - q) / (1 - p)) = -Real.log ((1 - p) / (1 - q)) := by
    rw [Real.log_div (by linarith : 1 - q ≠ 0) (by linarith : 1 - p ≠ 0),
        Real.log_div (by linarith : 1 - p ≠ 0) (by linarith : 1 - q ≠ 0)]; ring
  unfold klBern
  rw [hneg1, hneg2]
  have hm1 : q * Real.log (p / q) < q * (p / q - 1) := mul_lt_mul_of_pos_left h1 hq0
  have hm2 : (1 - q) * Real.log ((1 - p) / (1 - q)) ≤ (1 - q) * ((1 - p) / (1 - q) - 1) :=
    mul_le_mul_of_nonneg_left h2 (by linarith)
  have hsum : q * (p / q - 1) + (1 - q) * ((1 - p) / (1 - q) - 1) = 0 := by
    field_simp [hq0.ne', (by linarith : 1 - q ≠ 0)]
  linarith

theorem klBern_eq_zero_iff {q p : ℝ} (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1) :
    klBern q p = 0 ↔ q = p := by
  constructor
  · intro h
    by_contra hne
    exact (klBern_pos_of_ne hq0 hq1 hp0 hp1 hne).ne' h
  · rintro rfl
    unfold klBern
    rw [div_self hq0.ne', div_self (by linarith : 1 - q ≠ 0), Real.log_one]
    ring

/-- Recalibrating logit `logit p` to the empirical bucket probability `q` reduces
expected binary cross-entropy by exactly `klBern q p`. -/
theorem klBern_eq_logLoss_sub {q p : ℝ} (hq0 : 0 < q) (hq1 : q < 1)
    (hp0 : 0 < p) (hp1 : p < 1) :
    logLoss q (logit p) - logLoss q (logit q) = klBern q p := by
  unfold logLoss
  rw [sigmoid_logit hp0 hp1, sigmoid_logit hq0 hq1]
  have h1 := expected_logLoss_decomp hq0 hq1 hp0 hp1
  have h2 := expected_logLoss_decomp hq0 hq1 hq0 hq1
  have h0 : klBern q q = 0 := (klBern_eq_zero_iff hq0 hq1 hq0 hq1).mpr rfl
  linarith

end MinArc.Math

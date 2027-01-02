import Std

namespace MinArc.Spectral.Amplitude

-- Ordered-scalar interface. No enumeration, discretization or differentiability
-- assumptions are needed for the interval result. For real scalars use
-- lo = -1, hi = 1, d = ridge + sum(delta²), c = sum(delta * residual).
structure Laws (R : Type) [LE R] [Sub R] [Mul R] [OfNat R 0] where
  selfSub : ∀ a : R, a-a = 0
  trans : ∀ {a b c : R}, a ≤ b → b ≤ c → a ≤ c
  flip : ∀ {a b : R}, ¬ a ≤ b → b ≤ a
  refl : ∀ a : R, a ≤ a
  subNonneg : ∀ {a b : R}, a ≤ b → 0 ≤ b-a
  subMono : ∀ {a b : R} (c : R), a ≤ b → a-c ≤ b-c
  subAnti : ∀ {a b : R} (c : R), a ≤ b → c-b ≤ c-a
  sqMono : ∀ {a b : R}, 0 ≤ a → a ≤ b → a*a ≤ b*b
  sqFlip : ∀ a b : R, (a-b)*(a-b) = (b-a)*(b-a)
  sqMin : ∀ a b : R, (a-a)*(a-a) ≤ b*b
  mulMono : ∀ {a b d : R}, 0 ≤ d → a ≤ b → d*a ≤ d*b

section
variable {R : Type} [LE R] [Sub R] [Mul R] [OfNat R 0] [DecidableRel (α := R) (· ≤ ·)]

def clip (lo hi u : R) := if u ≤ lo then lo else if hi ≤ u then hi else u
def objective (d c a : R) := (d*a-c)*(d*a-c)

-- The objective is the squared residual of the ridge normal equation.
-- For d > 0 it differs from d times ridge loss only by a constant.
theorem continuousMinimum (L : Laws R) (lo hi d c u : R)
    (bounds : lo ≤ hi) (hd : 0 ≤ d) (normal : d*u = c) :
    lo ≤ clip lo hi u ∧ clip lo hi u ≤ hi ∧
    ∀ a : R, lo ≤ a → a ≤ hi → objective d c (clip lo hi u) ≤ objective d c a := by
  subst c
  unfold clip objective
  split
  · rename_i left
    refine ⟨L.refl _,bounds,?_⟩
    intro a ha _
    exact L.sqMono (L.subNonneg (L.mulMono hd left)) (L.subMono _ (L.mulMono hd ha))
  split
  · rename_i right
    refine ⟨bounds,L.refl _,?_⟩
    intro a _ ha
    rw [L.sqFlip (d*hi),L.sqFlip (d*a)]
    exact L.sqMono (L.subNonneg (L.mulMono hd right)) (L.subAnti _ (L.mulMono hd ha))
  · rename_i left right
    exact ⟨L.flip left,L.flip right,fun _ _ _ => L.sqMin _ _⟩

theorem monotone (L : Laws R) (lo hi x y : R) (bounds : lo ≤ hi) (xy : x ≤ y) :
    clip lo hi x ≤ clip lo hi y := by
  unfold clip
  by_cases yl : y ≤ lo
  · rw [if_pos yl,if_pos (L.trans xy yl)]
    exact L.refl _
  rw [if_neg yl]
  by_cases xl : x ≤ lo
  · rw [if_pos xl]
    split
    · exact bounds
    · exact L.flip yl
  rw [if_neg xl]
  by_cases hx : hi ≤ x
  · rw [if_pos hx,if_pos (L.trans hx xy)]
    exact L.refl _
  rw [if_neg hx]
  split
  · exact L.flip hx
  · exact xy

-- The clipped solution is nonexpansive in the unconstrained optimum.
-- For ordered real inputs this is the 1-Lipschitz continuity bound.
theorem clipLipschitz (L : Laws R) (lo hi x y : R) (xy : x ≤ y) :
    clip lo hi y - clip lo hi x ≤ y-x := by
  unfold clip
  by_cases yl : y ≤ lo
  · rw [if_pos yl, if_pos (L.trans xy yl)]
    rw [L.selfSub]; exact L.subNonneg xy
  rw [if_neg yl]
  by_cases xl : x ≤ lo
  · rw [if_pos xl]
    split
    · rename_i hy
      exact L.trans (L.subMono _ hy) (L.subAnti _ xl)
    · exact L.subAnti _ xl
  rw [if_neg xl]
  by_cases hx : hi ≤ x
  · rw [if_pos hx,if_pos (L.trans hx xy)]
    rw [L.selfSub]; exact L.subNonneg xy
  rw [if_neg hx]
  split
  · rename_i hy
    exact L.subMono _ hy
  · exact L.refl _

end

-- Round to nearest with ties away from zero, then saturate.
def nearest (t d : Int) :=
  if t < 0 then -((-t+d/2)/d) else (t+d/2)/d

def gain (c d : Int) :=
  if d ≤ c then 32768 else if c ≤ -d then -32768 else nearest (32768*c) d

theorem halfStep (t d : Int) (hd : 0 < d) :
    -d ≤ 2*(d*nearest t d-t) ∧ 2*(d*nearest t d-t) ≤ d := by
  have h (x : Int) : -d ≤ 2*(d*((x+d/2)/d)-x) ∧ 2*(d*((x+d/2)/d)-x) ≤ d := by
    have a := Int.ediv_add_emod (x+d/2) d
    have b := Int.emod_lt_of_pos (x+d/2) hd
    have e := Int.emod_nonneg (x+d/2) (show d ≠ 0 by omega)
    omega
  unfold nearest
  split
  · rw [Int.mul_neg]
    have k := h (-t)
    omega
  · exact h t

theorem gainBound (c d : Int) (hd : 0 < d) :
    -32768 ≤ gain c d ∧ gain c d ≤ 32768 := by
  unfold gain
  split
  · omega
  split
  · omega
  · have h := halfStep (32768*c) d hd
    by_cases up : nearest (32768*c) d ≥ 32769
    · have a := Int.mul_le_mul_of_nonneg_left up (show 0 ≤ d by omega)
      omega
    by_cases low : nearest (32768*c) d ≤ -32769
    · have a := Int.mul_le_mul_of_nonneg_left low (show 0 ≤ d by omega)
      omega
    omega

theorem gridMinimum (c d a : Int) (hd : 0 < d) (ha : -32768 ≤ a ∧ a ≤ 32768) :
    objective d (32768*c) (gain c d) ≤ objective d (32768*c) a := by
  unfold objective gain
  split
  · have h := Int.mul_le_mul_of_nonneg_left ha.2 (show 0 ≤ d by omega)
    rw [Int.mul_comm d 32768, ← Int.neg_mul_neg (32768*d-32768*c),
        ← Int.neg_mul_neg (d*a-32768*c)]
    exact Int.mul_self_le_mul_self (by omega) (by omega)
  split
  · have h := Int.mul_le_mul_of_nonneg_left ha.1 (show 0 ≤ d by omega)
    exact Int.mul_self_le_mul_self (by omega) (by omega)
  · let g := nearest (32768*c) d
    have h := halfStep (32768*c) d hd
    change (d*g-32768*c)*(d*g-32768*c) ≤ _
    change -d ≤ 2*(d*g-32768*c) ∧ 2*(d*g-32768*c) ≤ d at h
    by_cases eq : a=g
    · rw [eq]; exact Int.le_refl _
    have sep : d*a ≥ d*g+d ∨ d*a ≤ d*g-d := by
      by_cases gt : g < a
      · have b := Int.mul_le_mul_of_nonneg_left (show g+1 ≤ a by omega) (show 0 ≤ d by omega)
        rw [Int.mul_add,Int.mul_one] at b
        omega
      · have b := Int.mul_le_mul_of_nonneg_left (show a+1 ≤ g by omega) (show 0 ≤ d by omega)
        rw [Int.mul_add,Int.mul_one] at b
        omega
    have k : ∀ x y : Int, -y ≤ x → x ≤ y → x*x ≤ y*y := by
      intro x y l u
      by_cases pos : 0 ≤ x
      · exact Int.mul_self_le_mul_self pos u
      rw [← Int.neg_mul_neg x]
      exact Int.mul_self_le_mul_self (by omega) (by omega)
    rcases sep with hi | lo
    · exact k _ _ (by omega) (by omega)
    · rw [← Int.neg_mul_neg (d*a-32768*c)]
      exact k _ _ (by omega) (by omega)

-- In integer units the output stays between the two signed endpoints.
theorem withinEndpoints (c d delta : Int) (hd : 0 < d) :
    let out := (gain c d * delta).tdiv 32768
    min (-delta) delta ≤ out ∧ out ≤ max (-delta) delta := by
  have b := gainBound c d hd
  have h : -32768 * max (-delta) delta ≤ gain c d * delta ∧
      gain c d * delta ≤ 32768 * max (-delta) delta := by
    by_cases pos : 0 ≤ delta
    · have l := Int.mul_le_mul_of_nonneg_right b.1 pos
      have u := Int.mul_le_mul_of_nonneg_right b.2 pos
      omega
    · have l := Int.mul_le_mul_of_nonneg_right b.1 (show 0 ≤ -delta by omega)
      have u := Int.mul_le_mul_of_nonneg_right b.2 (show 0 ≤ -delta by omega)
      simp only [Int.mul_neg] at l u
      omega
  generalize gain c d * delta = v at *
  cases v <;> simp [Int.tdiv] at * <;> omega

end MinArc.Spectral.Amplitude

namespace MinArc.Spectral.Amplitude

-- Remove the normal-equation scaling to compare the actual quadratic
-- part of the fitted objective. Its constant term does not affect selection.
def quadratic (d z a : Int) := (d*a)*a - z*a - z*a

theorem completion (d z a : Int) :
    objective d z a = d*quadratic d z a + z*z := by
  unfold objective quadratic
  rw [Int.sub_mul,Int.mul_sub,Int.mul_sub,Int.mul_sub,Int.mul_sub]
  have h : d*a*z = d*(z*a) := by rw [Int.mul_assoc,Int.mul_comm a z]
  have k : z*(d*a) = d*(z*a) := by rw [Int.mul_comm z (d*a),h]
  have j : d*a*(d*a) = d*(d*a*a) := by
    rw [← Int.mul_assoc (d*a),Int.mul_comm (d*a) d,Int.mul_assoc d (d*a)]
  rw [h,k,j]
  omega

theorem quadraticMinimum (c d a : Int) (hd : 0 < d) (ha : -32768 ≤ a ∧ a ≤ 32768) :
    quadratic d (32768*c) (gain c d) ≤ quadratic d (32768*c) a := by
  have h := gridMinimum c d a hd ha
  rw [completion,completion] at h
  apply Classical.byContradiction
  intro bad
  have k := Int.mul_lt_mul_of_pos_left (Int.lt_of_not_ge bad) hd
  omega

structure Stats where
  cross : Int
  energy : Int

def update (decay : Int) (s : Stats) (observation : Int × Int) : Stats :=
  let (delta,residual) := observation
  ⟨s.cross + delta*residual - s.cross.tdiv decay,
   s.energy + delta*delta - s.energy.tdiv decay⟩

def history (decay : Int) (obs : Nat → Int × Int) : Nat → Stats
  | 0 => ⟨0,0⟩
  | i+1 => update decay (history decay obs i) (obs i)

def predict (decay ridge : Int) (obs : Nat → Int × Int) (t : Nat) :=
  let state := history decay obs t
  gain state.cross (state.energy+ridge)

theorem causal (decay ridge : Int) (x y : Nat → Int × Int) (t : Nat)
    (same : ∀ j < t, x j = y j) : predict decay ridge x t = predict decay ridge y t := by
  have h : history decay x t = history decay y t := by
    induction t with
    | zero => rfl
    | succ i ih =>
      rw [history,history,ih (fun j h => same j (by omega)),same i (by omega)]
  simp only [predict,h]

end MinArc.Spectral.Amplitude

import Init
import Init.Omega

namespace MinArc.Width

-- x/y is the reciprocal probability assigned to a realized outcome.
-- At precision s the code length in bits lies between a/s and b/s.
def Band (x y s a b : Nat) : Prop :=
  2^a * y^s ≤ x^s ∧ x^s ≤ 2^b * y^s

-- Binary log extraction keeps a scaled mantissa between l and h.
def Mantissa (x y s v unit l h : Nat) : Prop :=
  (2^v * y^s)*l ≤ x^s * unit ∧ x^s * unit ≤ (2^v * y^s)*h

theorem finish {x y s v u l h : Nat} (pos : u > 0)
    (m : Mantissa x y s v u l h) (lo : u ≤ l) (hi : h ≤ 2*u) :
    Band x y s v (v+1) := by
  constructor
  · exact Nat.le_of_mul_le_mul_right
      (Nat.le_trans (Nat.mul_le_mul_left _ lo) m.1) pos
  · apply Nat.le_of_mul_le_mul_right _ pos
    rw [Nat.pow_succ]
    calc
      _ ≤ _ := m.2
      _ ≤ _ := Nat.mul_le_mul_left _ hi
      _ = _ := by ac_rfl

theorem squareStep {x y s v u l h bit low high : Nat} (pos : u > 0)
    (m : Mantissa x y s v u l h)
    (down : 2^bit * low * u ≤ l*l) (up : h*h ≤ 2^bit * high * u) :
    Mantissa x y (s+s) (v+v+bit) u low high := by
  unfold Mantissa
  rw [Nat.pow_add, Nat.pow_add, Nat.pow_add, Nat.pow_add]
  constructor
  · apply Nat.le_of_mul_le_mul_right _ pos
    calc
      _ = (2^v*y^s)*(2^v*y^s)*(2^bit*low*u) := by ac_rfl
      _ ≤ _ := Nat.mul_le_mul_left _ down
      _ = (2^v*y^s*l)*(2^v*y^s*l) := by ac_rfl
      _ ≤ _ := Nat.mul_le_mul m.1 m.1
      _ = _ := by ac_rfl
  · apply Nat.le_of_mul_le_mul_right _ pos
    calc
      _ = (x^s*u)*(x^s*u) := by ac_rfl
      _ ≤ _ := Nat.mul_le_mul m.2 m.2
      _ = (2^v*y^s)*(2^v*y^s)*(h*h) := by ac_rfl
      _ ≤ _ := Nat.mul_le_mul_left _ up
      _ = _ := by ac_rfl

theorem compose {x y z w s a b c d : Nat}
    (p : Band x y s a b) (q : Band z w s c d) :
    Band (x*z) (y*w) s (a+c) (b+d) := by
  unfold Band
  simp only [Nat.pow_add, Nat.mul_pow]
  constructor
  · calc
      _ = (2^a*y^s)*(2^c*w^s) := by ac_rfl
      _ ≤ _ := Nat.mul_le_mul p.1 q.1
  · calc
      _ ≤ _ := Nat.mul_le_mul p.2 q.2
      _ = _ := by ac_rfl

-- A positive lower bound means the wider predictor assigns the observed
-- sequence at least 2^(gain/scale) times the likelihood of the control.
theorem information {x y z w s a b c d gain : Nat}
    (base : Band x y s a b) (wide : Band z w s c d)
    (gap : d + gain ≤ a) :
    2^gain * (z*y)^s ≤ (x*w)^s := by
  rw [Nat.mul_pow, Nat.mul_pow]
  calc
    _ ≤ _ := Nat.mul_le_mul_left _ (Nat.mul_le_mul_right _ wide.2)
    _ = (2^(d+gain) * y^s) * w^s := by rw [Nat.pow_add]; ac_rfl
    _ ≤ _ := Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ (Nat.pow_le_pow_right (by decide) gap))
    _ ≤ _ := Nat.mul_le_mul_right _ base.1

-- Signed regret is measured relative to the same events. The aggregate
-- rounding interval grows by one Q24 tick per decision in either direction.
theorem regret (base wide gain harm n actualBase actualWide : Int)
    (account : base-wide = gain-harm)
    (b : base ≤ actualBase ∧ actualBase ≤ base+n)
    (w : wide ≤ actualWide ∧ actualWide ≤ wide+n) :
    gain-harm-n ≤ actualBase-actualWide ∧
    actualBase-actualWide ≤ gain-harm+n := by omega

theorem payback (oldStream newStream oldReader newReader fixed : Nat) :
    newStream + newReader + fixed < oldStream + oldReader + fixed ↔
    (newReader : Int) - oldReader < (oldStream : Int) - newStream := by omega

theorem noGain (base : Nat) (prices : List Nat)
    (h : ∀ p ∈ prices, base ≤ p) :
    ¬ ∃ p ∈ prices, p < base := by
  rintro ⟨p,hp,lt⟩
  exact Nat.not_lt_of_ge (h p hp) lt


-- One decision costs [t,t+1] ticks. Composition charges one tick per
-- event to the upper endpoint, independently of forecast adaptation.
theorem addDecision {x y z w s a t count : Nat}
    (past : Band x y s a (a+count)) (next : Band z w s t (t+1)) :
    Band (x*z) (y*w) s (a+t) (a+t+(count+1)) := by
  rw [show a+t+(count+1) = a+count+(t+1) by omega]
  exact compose past next

-- The union of tested plans includes the control. No assumption of
-- monotonic improvement or interpolation between hidden widths.
theorem menuRegret (base best n : Nat) (plans : List Nat)
    (attained : best ∈ plans) (minimal : ∀ p ∈ plans, best ≤ p)
    (inc : base ∈ plans) :
    (∀ p ∈ plans, base + n - p ≤ base - best + n) ∧
    (∃ p ∈ plans, base - (p+n) = base - (best+n)) := by
  have h := minimal base inc
  constructor
  · intro p hp
    have k := minimal p hp
    omega
  · exact ⟨best,attained,rfl⟩

-- Even a selector with free file boundaries cannot beat the sum of
-- per-file minima while using the same frozen forecasts.
theorem oracle (rows : List (Nat × Nat))
    (h : ∀ r ∈ rows, r.1 ≤ r.2) :
    (rows.map Prod.fst).sum ≤ (rows.map Prod.snd).sum := by
  induction rows with
  | nil => simp
  | cons r rs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (h r (by simp)) (ih (fun x hx => h x (by simp [hx])))

theorem startBand {x y v u l h : Nat}
    (down : l * (2^v*y) ≤ x*u) (up : x*u ≤ h * (2^v*y)) :
    Mantissa x y 1 v u l h := by
  unfold Mantissa
  rw [Nat.pow_one, Nat.pow_one, Nat.mul_comm _ l, Nat.mul_comm _ h]
  exact ⟨down,up⟩

theorem resolution : 18014432 * 1000 < 135 * (8 * 16777216) := by decide

-- Count help and damage separately; a large gross gain can coexist
-- with a net loss if changes on other bits erase it.
def gross (rows : List (Nat × Nat)) :=
  (rows.map (fun r => r.1 - r.2)).sum

def damage (rows : List (Nat × Nat)) :=
  (rows.map (fun r => r.2 - r.1)).sum

theorem cancellation (rows : List (Nat × Nat)) :
    (rows.map Prod.fst).sum + damage rows =
    (rows.map Prod.snd).sum + gross rows := by
  induction rows with
  | nil => simp [damage, gross]
  | cons r rs ih =>
    simp only [damage, gross, List.map_cons, List.sum_cons] at *
    omega

-- If even the nearest competing score is more than one aggregate
-- rounding allowance away, the ideal ordering is strict too.
theorem separated (base wider n : Nat) (h : base+n < wider) :
    ∀ control candidate : Nat, control ≤ base+n → wider ≤ candidate →
      control < candidate := by
  intros
  omega

end MinArc.Width

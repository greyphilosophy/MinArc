import Std

/-!
# Complementarity under log loss

Each row records the two probabilities assigned to the bit that occurred,
as positive numerators over a shared denominator (which can vary by row).
For Q15 bins use the odd midpoint numerators from Fixed.lean. For binary
forecasts unequal observed probabilities are equivalent to disagreement.
Products compare cumulative log loss exactly, with no floating point logs.

Both experts must continue learning on the same history regardless of routing.
A context is a bucket known before the bit. Grouping rows by bucket preserves
products. Choosing the winner of each bucket after observing the data gives
an upper bound. A decoder needs a reproducible rule or paid side information.
-/
namespace MinArc.Disagreement

structure Row where
  a : Nat
  b : Nat
  posA : 0 < a
  posB : 0 < b

abbrev Trace := List Row

def score (f : Row → Nat) : Trace → Nat
  | [] => 1
  | r::rs => f r * score f rs
def best (xs : Trace) := max (score Row.a xs) (score Row.b xs)
def oracle (xs : Trace) := score (fun r => max r.a r.b) xs

theorem positive (xs : Trace) (f : Row → Nat) (h : ∀ r, 0 < f r) :
    0 < score f xs := by
  induction xs with
  | nil => simp [score]
  | cons r rs ih => exact Nat.mul_pos (h r) ih

-- Exact characterization of strict gains over one reference forecast.
theorem improves (xs : Trace) (f g : Row → Nat) (hp : ∀ r, 0 < f r)
    (le : ∀ r, f r ≤ g r) :
    score f xs < score g xs ↔ ∃ r ∈ xs, f r < g r := by
  induction xs with
  | nil => simp [score]
  | cons r rs ih =>
    have tail : score f rs ≤ score g rs := by
      clear ih
      induction rs with
      | nil => exact Nat.le_refl _
      | cons t ts ht => exact Nat.mul_le_mul (le t) ht
    change f r * score f rs < g r * score g rs ↔ _
    simp only [List.mem_cons, or_and_right, exists_or, exists_eq_left]
    constructor
    · intro h
      by_cases hr : f r < g r
      · exact Or.inl hr
      right
      apply ih.mp
      apply Classical.byContradiction
      intro ht
      exact (Nat.not_le.mpr h) (Nat.mul_le_mul (by omega) (by omega))
    · rintro (hr | ht)
      · exact Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_right hr (positive rs f hp))
          (Nat.mul_le_mul_left _ tail)
      · exact Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_left (ih.mpr ht) (hp r))
          (Nat.mul_le_mul_right _ (le r))

theorem complementary (xs : Trace) :
    best xs < oracle xs ↔
    (∃ r ∈ xs, r.a < r.b) ∧ (∃ r ∈ xs, r.b < r.a) := by
  have ha := improves xs Row.a (fun r => max r.a r.b) Row.posA (fun r => Nat.le_max_left _ _)
  have hb := improves xs Row.b (fun r => max r.a r.b) Row.posB (fun r => Nat.le_max_right _ _)
  unfold best oracle
  rw [Nat.max_lt, ha, hb]
  have l (a b : Nat) : a < max a b ↔ a < b := by omega
  have r (a b : Nat) : b < max a b ↔ b < a := by omega
  simp only [l, r]

-- A rule within the convex hull (including either endpoint)
-- cannot beat hindsight. Scale rational forecasts to the same denominator.
theorem ceiling (xs : Trace) (f : Row → Nat) (h : ∀ r, f r ≤ max r.a r.b) :
    score f xs ≤ oracle xs := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons r rs ih => exact Nat.mul_le_mul (h r) ih

-- For two known contexts, each fixed route chooses a single head per bucket.
def pick (b : Bool) (xs : Trace) := if b then score Row.b xs else score Row.a xs
def split (xs ys : Trace) := best xs * best ys

theorem routeBound (xs ys : Trace) (u v : Bool) :
    pick u xs * pick v ys ≤ split xs ys := by
  apply Nat.mul_le_mul <;> unfold pick best <;> split <;> omega

theorem attained (xs ys : Trace) :
    ∃ u v, pick u xs * pick v ys = split xs ys := by
  have choose (zs : Trace) : ∃ u, pick u zs = best zs := by
    exact ⟨decide (score Row.a zs ≤ score Row.b zs), by unfold pick best; split <;> simp_all <;> omega⟩
  obtain ⟨u,hu⟩ := choose xs
  obtain ⟨v,hv⟩ := choose ys
  exact ⟨u,v,by rw [hu,hv]; rfl⟩

theorem contextGain (xs ys : Trace) :
    best (xs ++ ys) < split xs ys ↔
      (score Row.a xs < score Row.b xs ∧ score Row.b ys < score Row.a ys) ∨
      (score Row.b xs < score Row.a xs ∧ score Row.a ys < score Row.b ys) := by
  have pa := positive xs Row.a Row.posA
  have pb := positive xs Row.b Row.posB
  have qa := positive ys Row.a Row.posA
  have qb := positive ys Row.b Row.posB
  have append (zs : Trace) (f : Row → Nat) : score f (zs ++ ys) = score f zs * score f ys := by
    induction zs with
    | nil => simp [score]
    | cons r rs ih => simp [score,ih,Nat.mul_assoc]
  have strict (a b c d : Nat) (ha : 0 < a) (hb : 0 < b) (hc : a ≤ c) (hd : b ≤ d) :
      a*b < c*d ↔ a < c ∨ b < d := by
    constructor
    · intro h
      by_cases e : a = c
      · subst c
        exact Or.inr ((Nat.mul_lt_mul_left ha).mp h)
      · omega
    · rintro (h | h)
      · exact Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_right h hb) (Nat.mul_le_mul_left _ hd)
      · exact Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_left h ha) (Nat.mul_le_mul_right _ hc)
  unfold split best
  rw [append, append, Nat.max_lt, strict _ _ _ _ pa qa (by omega) (by omega),
      strict _ _ _ _ pb qb (by omega) (by omega)]
  omega

-- Strict ideal gain after charging k bits. Equality only breaks even.
theorem reject (xs ys : Trace) (k : Nat)
    (h : split xs ys ≤ 2^k * best (xs ++ ys)) (u v : Bool) :
    pick u xs * pick v ys ≤ 2^k * best (xs ++ ys) :=
  Nat.le_trans (routeBound xs ys u v) h

-- Allow different decisions even on repeated identical rows.
def routed : Trace → List Bool → Nat
  | [], _ => 1
  | r::rs, [] => r.a * routed rs []
  | r::rs, u::us => (if u then r.b else r.a) * routed rs us

theorem routeCeiling (xs : Trace) (us : List Bool) : routed xs us ≤ oracle xs := by
  induction xs generalizing us with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    cases us with
    | nil => exact Nat.mul_le_mul (Nat.le_max_left _ _) (ih [])
    | cons u us =>
      cases u
      · exact Nat.mul_le_mul (Nat.le_max_left _ _) (ih us)
      · exact Nat.mul_le_mul (Nat.le_max_right _ _) (ih us)

theorem affordable (xs ys : Trace) (k : Nat) :
    (∃ u v, 2^k * best (xs ++ ys) < pick u xs * pick v ys) ↔
    2^k * best (xs ++ ys) < split xs ys := by
  constructor
  · rintro ⟨u,v,h⟩
    exact Nat.lt_of_lt_of_le h (routeBound xs ys u v)
  · obtain ⟨u,v,h⟩ := attained xs ys
    exact fun h' => ⟨u,v,by rw [h]; exact h'⟩

-- Denominator four. Both experts score 9/256. The assignment of rows
-- to contexts alone determines whether a two-entry routing table helps.
def left : Row := ⟨3,1,by decide,by decide⟩
def right : Row := ⟨1,3,by decide,by decide⟩

theorem samePredictions :
    best [left,right,left,right] = 9 ∧
    oracle [left,right,left,right] = 81 ∧
    split [left,right] [left,right] = 9 ∧
    split [left,left] [right,right] = 81 ∧
    2^3 * 9 < 81 ∧ 81 ≤ 2^4 * 9 := by decide

-- The equal mixture assigns 2/4 on each event. It strictly improves even
-- when no fixed choice of one head per context can help.
theorem mixtureOpportunity :
    score (fun r => (r.a + r.b) / 2) [left,right,left,right] = 16 ∧
    split [left,right] [left,right] < 16 := by decide

theorem disagreementAlone :
    left.a ≠ left.b ∧ oracle [left,left] = best [left,left] := by decide

end MinArc.Disagreement

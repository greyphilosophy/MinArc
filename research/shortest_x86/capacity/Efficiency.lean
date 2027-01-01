import Std

namespace Capacity.Efficiency

-- Prices are nonnegative Q24 bit charges on the same realized outcome.
-- The counterfactual restores just the preceding mixer update.
structure Pair where
  before : Nat
  after : Nat

def saved (x : Pair) := x.before - x.after
def lost (x : Pair) := x.after - x.before
def total (f : Pair → Nat) (xs : List Pair) := (xs.map f).sum

theorem balance (xs : List Pair) :
    total Pair.before xs + total lost xs = total Pair.after xs + total saved xs := by
  unfold total
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    unfold lost saved at *
    omega

-- A frozen selector may keep the actual output or use its paired
-- counterfactual. Neither downstream learning nor features may change.
theorem optimistic (xs : List Pair) (usePrevious : Pair → Bool) :
    total Pair.after xs ≤ total (fun x => if usePrevious x then x.before else x.after) xs
      + total lost xs := by
  unfold total
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    cases h : usePrevious x <;> simp only [h, Bool.false_eq_true, ↓reduceIte]
    all_goals unfold lost at *; omega

-- Even a per-occurrence oracle cannot do better.
theorem oracle (xs : List Pair) :
    total Pair.after xs = total (fun x => min x.before x.after) xs + total lost xs := by
  unfold total
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    unfold lost at *
    omega

-- Signed net gain per changed probability is (saved-lost)/changed.
-- Cross multiplication compares against any nonnegative rational floor.
def clears (saved lost changed numerator denominator : Nat) : Prop :=
  0 < changed ∧ 0 < denominator ∧
  lost*denominator + numerator*changed < saved*denominator

theorem profitable (s l n a b : Nat) (h : clears s l n a b) : l < s := by
  apply Nat.lt_of_not_ge
  intro hle
  have := Nat.mul_le_mul_right b hle
  unfold clears at h
  omega

-- A better probability may still leave the MAP decision wrong.
def wrong (assigned : Nat) := if assigned < 16384 then 1 else 0

theorem flips (p q : Nat) :
    wrong q + (if 16384 ≤ q ∧ p < 16384 then 1 else 0) =
    wrong p + (if 16384 ≤ p ∧ q < 16384 then 1 else 0) := by
  unfold wrong
  repeat' split
  all_goals omega

theorem reject (after lost main packed extra incumbent : Nat)
    (oracleBound : after ≤ main * 134217728 + lost)
    (strict : incumbent * 134217728 + lost <
      after + (61369 + packed + extra)*134217728) :
    incumbent < 61369 + packed + extra + main := by omega

end Capacity.Efficiency

namespace Capacity.Efficiency

-- Positive net charge improvement per affected forecast is equivalent
-- to a smaller total charge on the same decisions. Unchanged outputs
-- cancel. The divisor must be positive for the ratio to be defined.
theorem perChange (xs : List Pair) (changed : Nat) (nonzero : 0 < changed) :
    clears (total saved xs) (total lost xs) changed 0 1 ↔
    total Pair.after xs < total Pair.before xs := by
  have := balance xs
  simp only [clears, Nat.mul_one, Nat.zero_mul, Nat.add_zero]
  omega

-- Even the best frozen selector must cover the full fee, in matching units.
theorem overhead (lost after fee target : Nat)
    (gap : target + lost < after + fee) (selected : Nat)
    (feasible : after ≤ selected + lost) : target < selected + fee := by omega

end Capacity.Efficiency

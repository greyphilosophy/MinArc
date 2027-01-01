import Std

namespace Preflight
private theorem card {R : Type} [DecidableEq R] (xs ys : List R)
    (h : xs.Nodup) (sub : xs ⊆ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨head,tail⟩ := List.nodup_cons.mp h
    have mem : x ∈ ys := sub (by simp)
    have small := ih (ys.erase x) tail (by
      intro z hz
      have ne : z ≠ x := fun eq => head (eq ▸ hz)
      exact (List.mem_erase_of_ne ne).mpr (sub (by simp [hz])))
    rw [List.length_erase_of_mem mem] at small
    have := List.length_pos_of_mem mem
    simp only [List.length_cons]
    omega


-- A width-d bilinear interface is a sum of d outer products.
-- r may be any subadditive rank bound satisfying these hypotheses.
theorem rankBudget {M : Type} [Add M] [Zero M] (r : M → Nat)
    (zero : r 0 = 0) (sub : ∀ x y, r (x + y) ≤ r x + r y)
    (xs : List M) (one : ∀ x ∈ xs, r x ≤ 1) :
    r xs.sum ≤ xs.length := by
  induction xs with
  | nil => simp [zero]
  | cons x xs ih =>
    have a := one x (by simp)
    have b := ih (fun y hy => one y (by simp [hy]))
    rw [List.sum_cons, List.length_cons]
    have := sub x xs.sum
    omega

-- One scalar state coordinate cannot realize this Hankel minor.
theorem hankel (a b c d : Int) (h : a*d ≠ b*c) :
    ¬ ∃ u v x y : Int, a = u*x ∧ b = u*y ∧ c = v*x ∧ d = v*y := by
  rintro ⟨u,v,x,y,rfl,rfl,rfl,rfl⟩
  exact h (by ac_rfl)

-- Subtracting a reference context removes an affine output bias.
theorem output (u v x y b : Int) :
    (u*x+b) - (v*x+b) = (u-v)*x ∧
    (u*y+b) - (v*y+b) = (u-v)*y := by
  simp only [Int.sub_mul]
  omega

-- Each distinct output row needs a different deterministic state.
theorem memory {S R : Type} [DecidableEq R] (states : List S) (readout : S → R)
    (rows : List R) (distinct : rows.Nodup) (covers : rows ⊆ states.map readout) :
    rows.length ≤ states.length := by
  simpa using card rows (states.map readout) distinct covers

-- A scalar hinge max(0,x-t) bends at only one integer center.
theorem hinge (x t : Int) (h : x ≠ t) :
    max 0 (x-1-t) + max 0 (x+1-t) = 2 * max 0 (x-t) := by omega

theorem expressivity (centers knots : List Int) (unique : centers.Nodup)
    (affineOutside : ∀ i ∈ centers, i ∉ knots → False) :
    centers.length ≤ knots.length :=
  card centers knots unique (fun i hi => by
    apply Classical.byContradiction
    intro hn
    exact affineOutside i hi hn)

theorem mdl (fixed reader payload floor incumbent : Nat)
    (bound : floor ≤ payload) (expensive : incumbent < fixed + reader + floor) :
    incumbent < fixed + reader + payload := by omega

-- Conditional on the contest entries being admissible in the comparison.
theorem witnesses (opt : Nat) (feasible : ∀ n ∈ [561481,513986,511909], opt ≤ n) :
    opt ≤ 511909 := feasible _ (by decide)

-- A common row basis must cover the stacked block. The dimension
-- identity for the intersection is an explicit premise.
theorem sharedBudget (a b joint shared width : Nat)
    (dim : joint + shared = a + b) (covers : joint ≤ width) :
    a + b ≤ width + shared := by omega

-- Exact 99% energy test, after clearing positive denominators.
theorem firstCrossing (e : Nat → Nat) (k : Nat)
    (hit : 100 * e k ≤ e 0) (prior : ∀ i < k, e 0 < 100 * e i) :
    100 * e k ≤ e 0 ∧ ∀ j, 100 * e j ≤ e 0 → k ≤ j := by
  refine ⟨hit, ?_⟩
  intro j hj
  exact Nat.le_of_not_gt fun h => Nat.not_lt_of_ge hj (prior j h)

theorem rankUpgrade (oldModel extra oldStream newStream : Nat) :
    oldModel + extra + newStream < oldModel + oldStream ↔
      extra + newStream < oldStream := by omega

end Preflight

namespace Preflight.Residual

-- A sample stores the preceding MAP mistakes and the next innovation.
abbrev Sample := List Bool × Int

def mass (xs : List Sample) (word : List Bool) : Int :=
  (xs.map fun x => if x.1 = word then x.2 else 0).sum

def block (xs : List Sample) (past future : List Bool) : Int :=
  mass xs (past ++ future)

theorem shift (xs : List Sample) (u v : List Bool) (b : Bool) :
    block xs (u ++ [b]) v = block xs u (b :: v) := by
  simp [block, List.append_assoc]

-- The exact signed score compares the observed count with the sum
-- of the arithmetic coder's odd probability numerators.
def error (p y : Int) := 65536*y - (2*p+1)

theorem calibration (xs : List (Int × Int)) :
    (xs.map fun x => error x.1 x.2).sum =
    65536 * (xs.map Prod.snd).sum - (xs.map fun x => 2*x.1+1).sum := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    unfold error
    omega

theorem validCorrection (p delta : Int) (lo : 0 ≤ p) (hi : p ≤ 32767)
    (small : -min p (32767-p) ≤ delta) (large : delta ≤ min p (32767-p)) :
    0 ≤ p+delta ∧ p+delta ≤ 32767 := by omega

end Preflight.Residual

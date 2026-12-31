import Std.Tactic.BVDecide

namespace Specialization

-- Build identity includes the fixed compiler, dependencies and flags.
theorem reuse {Source Binary Input Output : Type} (build : Source → Binary)
    (run : Binary → Input → Output) (src : Source) (cached : Binary)
    (valid : cached = build src) (xs : List Input) :
    xs.map (run cached) = xs.map (fun i => run (build src) i) := by
  rw [valid]

-- All competing coders see the same upstream trace, each with private state.
theorem share {A B C S : Type} (up : A → B) (step : S → C → B → S)
    (init : S) (plan : C) (xs : List A) :
    (xs.map up).foldl (fun s x => step s plan x) init =
    xs.foldl (fun s x => step s plan (up x)) init := by
  induction xs generalizing init with
  | nil => rfl
  | cons x xs ih => exact ih _

-- Fixed overhead includes termination when required by the format.
theorem cut (fixed emitted future extra incumbent : Nat)
    (worse : incumbent < fixed + emitted) :
    incumbent < fixed + emitted + future + extra := by omega

theorem stableCut (b e f i j : Nat) (h : b < e ∨ b = e ∧ i ≤ j) :
    b < e+f ∨ b = e+f ∧ i ≤ j := by omega

-- Residual r is twice the signed prediction error. Changing prediction
-- by d changes its squared error in quarter units by 4*d*(r+d).
theorem quadratic (r d : Int) :
    (r+2*d)*(r+2*d) - r*r = 4*(d*(r+d)) := by
  rw [show 2*d = d+d by omega]
  simp only [Int.add_mul, Int.mul_add, Int.mul_comm r d]
  omega

theorem trust (p d : Int) (lo : 4096 ≤ p) (hi : p < 28672)
    (a : -4096 ≤ d) (b : d ≤ 4096) :
    0 ≤ p+d ∧ p+d < 32768 := by omega

theorem guard (p : BitVec 32) :
    (p - 4096#32 < 24576#32) ↔ (4096#32 ≤ p ∧ p < 28672#32) := by
  bv_decide

-- A verified decoder for compact context IDs proves no distinct contexts alias.
theorem quotient {A B C : Type} (context : A → B) (id : B → C) (back : C → B)
    (valid : ∀ x, back (id (context x)) = context x) (x y : A) :
    id (context x) = id (context y) ↔ context x = context y := by
  constructor
  · intro h
    exact (valid x).symm.trans ((congrArg back h).trans (valid y))
  · exact congrArg id

end Specialization

namespace Specialization

-- At -6 the derivative is -2661779. Express the change in terms of
-- distance k from that integer, including the quadratic remainder.
theorem proposal (k : Int) :
    0 ≤ k * (3559179*k - 2661779) := by
  by_cases h : k > 0
  · exact Int.mul_nonneg (by omega) (by omega)
  · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)

def price (packed : Nat) := 1080 + 37781 + 4573 + 18249 + 496323 + packed

-- Costs of two omitted suffixes can be arbitrary nonnegative amounts.
theorem measuredMinimum (left right : Nat) :
    price 13233 = 571239 ∧
    571239 < price 13254 ∧ 571239 < price 13255 ∧
    571239 < 61683 + 509675 + left ∧
    571239 < 61683 + 509598 + right := by
  unfold price
  omega

end Specialization

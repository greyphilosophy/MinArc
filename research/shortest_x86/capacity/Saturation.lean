import Std

namespace MinArc.Saturation

-- Squared-error savings from retaining the tail. Scaling all inputs
-- by the same positive denominator preserves the sign.
theorem gain (wide narrow y : Int) :
    (y-narrow)*(y-narrow) - (y-wide)*(y-wide) =
    (wide-narrow)*(y+y-wide-narrow) := by
  simp only [Int.sub_eq_add_neg, Int.mul_add, Int.add_mul, Int.neg_mul,
    Int.mul_neg, Int.neg_neg, Int.mul_comm]
  omega

def active (w block pos : Nat) (wide : Bool) :=
  if wide || pos % block < block / 8 then w else w / 4

theorem bounds (w block pos : Nat) (wide : Bool) (h : 4 ≤ w) :
    1 ≤ active w block pos wide ∧ active w block pos wide ≤ w := by
  unfold active
  split <;> omega

theorem probe (w block pos : Nat) (wide : Bool)
    (h : pos % block < block / 8) : active w block pos wide = w := by
  simp [active,h]

end MinArc.Saturation

import Std

namespace Seismic

-- Before flooring the next scale at one, its exact numerator over the
-- adaptation memory is positive and cannot grow faster than the cap.
def numerator (memory cap width err : Nat) :=
  (memory-1)*width + min err (width*cap)

theorem stable (m c w e : Nat) (hm : 2 ≤ m) (hw : 1 ≤ w) :
    0 < numerator m c w e ∧ numerator m c w e ≤ (m-1+c)*w := by
  have hp := Nat.mul_pos (show 0 < m-1 by omega) hw
  unfold numerator
  rw [Nat.add_mul, Nat.mul_comm c w]
  omega

-- No zero-frequency cells in the interior if the quantized smooth part
-- is monotone. This is conditional on the numerical implementation.
def cut (rank smooth : Nat) := rank+smooth
theorem occupied (rank lo hi : Nat) (mono : lo ≤ hi) :
    cut rank lo < cut (rank+1) hi := by unfold cut; omega

theorem prior (bits : Nat) (h : bits ≤ 28) : 0 < 2^bits ∧ 2^bits < 2^32 := by
  exact ⟨Nat.pow_pos (by decide),Nat.lt_of_le_of_lt (Nat.pow_le_pow_right (by decide) h) (by decide)⟩

theorem family : 1+4*3*5=61 := by decide
theorem factored (a b : Nat) :
    let q := a+b
    b^3*(8*q^2+9*a*q+3*a^2) + 15*a*q^4 + 3*a^5 =
    8*q^5+10*a^3*q^2 := by
  dsimp
  simp only [Nat.pow_succ,Nat.pow_zero,Nat.one_mul,Nat.mul_one,Nat.mul_add,Nat.add_mul,
      Nat.mul_assoc,Nat.mul_left_comm,Nat.mul_comm]
  simp only [← Nat.mul_assoc]
  omega
end Seismic

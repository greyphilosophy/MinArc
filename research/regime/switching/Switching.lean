import Std
namespace Switching

-- Integer likelihood scores after observing one bit. Retain a fraction
-- (d-1)/d of the posterior and spread the remainder equally over three arms.
def update (d total score : Nat) := 3 * (d - 1) * score + total

theorem uniformFloor (d s z : Nat) : s ≤ update d s z :=
  Nat.le_add_left _ _

theorem normalizer (d a b c : Nat) :
    let s := a+b+c
    update (d+1) s a + update (d+1) s b + update (d+1) s c =
      3 * (d+1) * s := by
  simp only [update, Nat.add_sub_cancel, Nat.mul_add, Nat.add_mul, Nat.one_mul, Nat.mul_one]
  omega

-- Finite measured packet costs. This theorem concerns arithmetic only.
def header := 4+1+1+3*(4+4+1+8+4)
theorem savings :
    header = 69 ∧
    1279175 + header + 22741 = [1304271,1301985,1303735].foldl min 1304566 ∧
    938912 + header + 8315 = [947296,973644,950098].foldl min 977863 ∧
    496651 + 13318 = 496757 + 13138 + 74 := by decide

end Switching

namespace Switching
def full (main packed : Nat) := 1098+packed+main+4573+37781+18275-4

theorem objectGain :
  full 496757 13138 = 571618 ∧ full 496660 13154 = 571537 ∧
  full 496660 13154 + 81 = full 496757 13138 ∧
  full 496660 13154 = 571000 + 537 := by decide
end Switching

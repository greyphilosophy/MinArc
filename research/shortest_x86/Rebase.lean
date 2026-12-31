import Std
namespace Rebase
def base (moving : Bool) (pc : Int) := if moving then pc else 0
def translate (m : Bool) (old now d : Int) := d + base m old - base m now
theorem preserve (m : Bool) (old now d : Int) :
    (translate m old now d + base m now) % 65536 = (d + base m old) % 65536 := by
  unfold translate
  rw [Int.sub_add_cancel]
theorem fixed (old now d : Int) : translate false old now d = d := by
  simp [translate,base]
theorem bounded (p k : Nat) (h : p ≤ 32767) :
    let delta := p*(32767-p)/(32768*2^k)
    delta ≤ p ∧ p+delta ≤ 32767 := by
  have hk : 0 < 2^k := Nat.pow_pos (by decide)
  have a : 32767-p ≤ 32768*2^k := by omega
  have b : p ≤ 32768*2^k := by omega
  have t := Nat.mul_le_mul_left p a
  have u := Nat.mul_le_mul_right (32767-p) b
  rw [Nat.mul_comm (32768*2^k)] at u
  rw [Nat.mul_comm p (32768*2^k)] at t
  rw [Nat.mul_comm (32767-p) (32768*2^k)] at u
  have v := Nat.div_le_of_le_mul t
  have w := Nat.div_le_of_le_mul u
  dsimp
  omega
end Rebase
example : 571670 < 61786 + 13313 + 496720 := by decide
example : 571670 < 61786 + 13329 + 496763 := by decide

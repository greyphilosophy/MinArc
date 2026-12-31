import Init

namespace FourRegion

def step (k : Nat) := if k < 6 then 8 else if k < 239 then 0 else if k = 239 then 64 else 2
def shift (k : Nat) := if k < 6 then 19 else if k < 239 then 31 else if k = 239 then 16 else 21
def high (k : Nat) := if k = 239 then 16 else if k ≥ 240 then 21 else if k < 6 then 19 else 31

theorem order (k : Nat) : high k = shift k := by
  unfold high shift
  repeat' split
  all_goals omega

-- All four steps are nonnegative, so truncation agrees with natural division.
theorem fuse (p k : Nat) (hp : p ≤ 32767) :
    p * (32767-p) / 32768 * step k / 128 =
    p * (32767-p) / (2 ^ shift k) := by
  have b := Nat.mul_le_mul hp (show 32767-p ≤ 32767 by omega)
  unfold step shift
  repeat' split
  all_goals omega

-- Moving the history read outside the eight-bit loop. The required low
-- bits survive unsigned wrap on every update before the eighth bit.
theorem previous (h pre i : Nat) (hi : i < 8) (hp : pre < 2^i) :
    ((h * 2^i + pre) % 4294967296) / 2^i % 256 = h % 256 := by
  have cases : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 ∨ i = 4 ∨ i = 5 ∨ i = 6 ∨ i = 7 := by omega
  rcases cases with h0|h0|h0|h0|h0|h0|h0|h0 <;> subst i <;> omega

-- The linker asserts an eight-byte init array on x86-64.
theorem single {α : Type} (f : α → α) (x : α) :
    [f].foldl (fun v init => init v) x = f x := rfl

end FourRegion

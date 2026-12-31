import Std

namespace ShortestX86.Historical

-- Two ten-bit counts and two two-bit probability indices. The four
-- byte-sized transition targets are copied unchanged.
def tag (a b x y : Nat) := a / 256 + 4 * (b / 256) + 16 * x + 64 * y

theorem unpack (a b x y : Nat) (ha : a < 1024) (hb : b < 1024)
    (hx : x < 4) (hy : y < 4) :
    let h := tag a b x y
    h < 256 ∧ a % 256 + 256 * (h % 4) = a ∧
    b % 256 + 256 * (h / 4 % 4) = b ∧ h / 16 % 4 = x ∧ h / 64 = y := by
  unfold tag
  omega

-- The rank of a byte in the sorted output is the size of the preceding
-- files plus its local offset. Distinct ordered intervals cannot overlap.
theorem distinct (a b len i j : Nat) (early : a + len ≤ b) (inside : i < len) :
    a + i < b + j := by omega

-- Same stream, independently charged executables.
example : 592292 + 23754 + 8434 = 624480 := by decide
example : 592292 + 23956 + 3408 = 619656 := by decide
example : 624480 - 619656 = 4824 := by decide
example : 632288 - 619656 = 12632 := by decide
example : 623068 - 592292 = 30776 := by decide
example : (23956 + 3408) - (632288 - 623068) = 18144 := by decide

end ShortestX86.Historical

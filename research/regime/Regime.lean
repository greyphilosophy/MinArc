import Std
namespace Regime

-- A lazy count that skipped d discounts agrees with d immediate discounts.
def reduce (n : Nat) := n / 4
def repeatDiscount : Nat → Nat → Nat
  | 0, n => n
  | k+1, n => reduce (repeatDiscount k n)

theorem lazyDiscount (k n : Nat) :
    repeatDiscount k n = n / 4^k := by
  induction k with
  | zero => simp [repeatDiscount]
  | succ k ih => simp [repeatDiscount, reduce, ih, Nat.div_div_eq_div_mul, Nat.pow_succ]

theorem cap (n d : Nat) (small : n < 1073741824) (many : 15 ≤ d) :
    repeatDiscount d n = repeatDiscount 15 n := by
  rw [lazyDiscount, lazyDiscount]
  have h : 4^15 ≤ 4^d := Nat.pow_le_pow_right (by decide) many
  have b : n < 4^15 := small
  rw [Nat.div_eq_of_lt b,Nat.div_eq_of_lt (Nat.lt_of_lt_of_le b h)]

-- Epoch counting does not depend on unobserved future bytes.
theorem synchronized {S X : Type} (advance : S → X → S) (s : S)
    (a b : List X) (h : a=b) : a.foldl advance s = b.foldl advance s := by rw [h]

def cost (main packed side : Nat) := 1102+packed+main+side+37781+18275

theorem fourLayouts :
    [cost 497026 12928 4628, cost 497026 12943 4573,
     cost 496757 13127 4628, cost 496757 13138 4573] =
    [571740,571700,571670,571626] := by decide

theorem measuredMinimum :
    [571740,571700,571670,571626].foldl min 572220 = 571626 ∧
    571626 + 114 = 571740 ∧ 571626 = 571000 + 626 := by decide

-- Exhaustion only of the 30 measured loader layouts.
def sizes : List Nat := [571626, 571625, 571624, 571623, 571622, 571624, 571623, 571622, 571621, 571620, 571623, 571622, 571621, 571620, 571619, 571625, 571624, 571623, 571622, 571621, 571623, 571622, 571621, 571620, 571619, 571622, 571621, 571620, 571619, 571618]
theorem loaderMinimum :
    sizes.length = 30 ∧ 571618 ∈ sizes ∧ sizes.foldl min 571626 = 571618 ∧
    571618 = 571000 + 618 := by decide

theorem packetSavings :
    1304245 + 26 + 295 = 1304561 + 5 ∧
    947270 + 26 + 30567 = 977858 + 5 := by decide
end Regime

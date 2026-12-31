import Std
namespace CalgaryPrecision
def prices : List Nat := [571618, 571618, 571610, 571799, 571793, 571775, 571768, 571699, 571691, 571902, 571894, 571996, 571989, 571777, 571770, 571670, 571663, 572060, 572051, 571901, 571893, 571764, 571757, 571677, 571668, 571956, 571947, 571677, 571668, 571676, 571667, 571671, 571663, 571688, 571680]
theorem attained : prices[2]? = some 571610 := by decide
theorem lower : ∀ p ∈ prices, 571610 ≤ p := by
  intro p h
  simp [prices] at h
  omega
theorem domain0 : 7636125 / 2 + 1 = (3818063 : Nat) := by decide
theorem domain1 : 796488 / 2 + 1 = (398245 : Nat) := by decide
theorem domain2 : 39113 / 2 + 1 = (19557 : Nat) := by decide
end CalgaryPrecision

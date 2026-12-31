namespace CyclePrice
def prices : List Nat := [695682 + 2790, 695239 + 2971, 695265 + 2971, 695374 + 2971, 695310 + 3001, 695312 + 3001, 695413 + 3001]
theorem minimum : 698210 ∈ prices ∧ (∀ x ∈ prices, 698210 ≤ x) := by
  simp [prices]
end CyclePrice

namespace LevinPrice
def prices : List Nat := [695682 + 2790, 698036 + 2922, 695453 + 3111, 695471 + 3029]
theorem minimum : 698472 ∈ prices ∧ (∀ x ∈ prices, 698472 ≤ x) := by
  simp [prices]
end LevinPrice

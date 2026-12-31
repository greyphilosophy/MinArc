namespace OverlapPrice

-- Control, match, repeat, both. Each term includes the full reader.
def prices : List Nat := [695682 + 2790, 696044 + 2821, 864470 + 2833, 856218 + 2849]

theorem bestMeasured : 698472 ∈ prices ∧ (∀ x ∈ prices, 698472 ≤ x) := by
  simp [prices]

end OverlapPrice

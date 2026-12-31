namespace LearnedPrice

-- Control, gate, member, joint, position. Each term includes the full reader.
def prices : List Nat := [695682 + 2790, 695991 + 3095, 694164 + 3089, 692798 + 3134, 691819 + 3144]

theorem bestMeasured : 694963 ∈ prices ∧ (∀ x ∈ prices, 694963 ≤ x) := by
  simp [prices]

end LearnedPrice

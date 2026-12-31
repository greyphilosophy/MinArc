namespace NeuralRoutePrices

-- Modes 0, 4, 5, 6, 7 in columns then rows order.
def costs : List Nat := [61369 + 493731 + 14399, 61369 + 493731 + 14420, 61369 + 494181 + 14715, 61369 + 494181 + 14731, 61369 + 493910 + 14728, 61369 + 493910 + 14733, 61369 + 494015 + 14735, 61369 + 494015 + 14749, 61369 + 493934 + 14758, 61369 + 493934 + 14757]

theorem measured : 569499 ∈ costs ∧ (∀ x ∈ costs, 569499 ≤ x) := by
  simp [costs]

end NeuralRoutePrices

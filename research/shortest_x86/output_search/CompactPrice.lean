import Init

namespace CompactPrice

-- Sequence, then augment. Each uses reference, shared, small order.
def prices : List Nat := [695965 + 2939, 695965 + 2827, 695965 + 2512, 695682 + 3486, 695682 + 3102, 695682 + 2790]

theorem bestMeasured : 698472 ∈ prices ∧ (∀ x ∈ prices, 698472 ≤ x) := by
  simp [prices]

theorem reduction : 3102 + 265 ≤ 3486 ∧
    2790 + 265 ≤ 3486 := by decide

theorem matched : 2790 = 2512 + 278 ∧
    695682 + 2790 + 5 =
    695965 + 2512 := by decide

end CompactPrice

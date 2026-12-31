import Init

namespace GrammarPrice

def sample0 : List Nat := [11670, 11664, 11682, 11668]
theorem prefixMin0 : 11664 ∈ sample0 ∧ (∀ x ∈ sample0, 11664 ≤ x) := by
  simp [sample0]

def sample1 : List Nat := [11446, 11444, 11452, 11447]
theorem prefixMin1 : 11444 ∈ sample1 ∧ (∀ x ∈ sample1, 11444 ≤ x) := by
  simp [sample1]

def full : List Nat := [695965 + 2939, 696268 + 3148, 695682 + 3486]
theorem bestMeasured : 698904 ∈ full ∧ (∀ x ∈ full, 698904 ≤ x) := by
  simp [full]

end GrammarPrice

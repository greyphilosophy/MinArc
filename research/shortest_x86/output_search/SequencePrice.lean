import Init

namespace SequencePrice

def sample0 : List Nat := [11753, 11732, 11641, 11609]
theorem prefixMin0 : 11609 ∈ sample0 ∧ (∀ x ∈ sample0, 11609 ≤ x) := by
  simp [sample0]

def sample1 : List Nat := [11703, 11678, 11579, 11560]
theorem prefixMin1 : 11560 ∈ sample1 ∧ (∀ x ∈ sample1, 11560 ≤ x) := by
  simp [sample1]

def full : List Nat := [696940 + 2548, 696201 + 2879, 695965 + 2939]
theorem bestMeasured : 698904 ∈ full ∧ (∀ x ∈ full, 698904 ≤ x) := by
  simp [full]

end SequencePrice

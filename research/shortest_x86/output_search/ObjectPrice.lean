import Init

namespace ObjectPrice

def sample0 : List Nat := [11902, 11987, 11919, 12001]
theorem prefixMin0 : 11902 ∈ sample0 ∧ (∀ x ∈ sample0, 11902 ≤ x) := by
  simp [sample0]

def sample1 : List Nat := [11867, 11868, 11879, 11882]
theorem prefixMin1 : 11867 ∈ sample1 ∧ (∀ x ∈ sample1, 11867 ≤ x) := by
  simp [sample1]

def full : List Nat := [699292 + 2212, 696940 + 2548, 697357 + 2555]
theorem bestMeasured : 699488 ∈ full ∧ (∀ x ∈ full, 699488 ≤ x) := by
  simp [full]

end ObjectPrice

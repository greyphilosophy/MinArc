import Init

namespace IndependentGraph

def group0 : List Nat := [8327, 8264, 8321, 8268, 8344, 8284, 8334, 8287, 8453, 8354, 8453, 8358]
theorem promoted0 : 8264 ∈ group0 ∧
    (∀ n ∈ group0, 8264 ≤ n) := by
  simp [group0]

def group1 : List Nat := [8356, 8294, 8360, 8296, 8373, 8307, 8372, 8312, 8475, 8369, 8495, 8390]
theorem promoted1 : 8294 ∈ group1 ∧
    (∀ n ∈ group1, 8294 ≤ n) := by
  simp [group1]

def full : List Nat := [700403 + 2085, 699292 + 2212, 701247 + 2233]
theorem bestMeasured : 701504 ∈ full ∧ (∀ n ∈ full, 701504 ≤ n) := by
  simp [full]

end IndependentGraph

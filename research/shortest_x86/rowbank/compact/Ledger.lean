import Layout
open Layout
def measured : List Nat := [13305, 13224, 13256, 13194, 13290, 13207, 13232, 13177, 13290, 13200, 13238, 13162, 13288, 13222, 13224, 13139]
theorem measuredMinimum :
    measured.length = 16 ∧ measured[15]? = some 13139 ∧
    price 13139 = 571078 ∧
    (∀ p ∈ measured, price 13139 ≤ price p) ∧
    price 13139 + 15 ≤ price 13305 := by native_decide

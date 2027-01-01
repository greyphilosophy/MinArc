import Layout
open Layout
def measured : List Nat := [13305, 13245, 13233, 13177, 13271, 13196, 13227, 13149, 13293, 13213, 13224, 13155, 13258, 13191, 13187, 13144]
theorem measuredMinimum :
    measured.length = 16 ∧ measured[15]? = some 13144 ∧
    price 13144 = 571083 ∧
    (∀ p ∈ measured, price 13144 ≤ price p) ∧
    price 13144 + 15 ≤ price 13305 := by decide +kernel

import Association
namespace Association

-- Sorted by plan name, non-column layout first within each pair.
def measured : List (Nat × Nat) := [
  (493552, 14476),
  (493552, 14458),
  (494177, 14601),
  (494177, 14592),
  (493583, 14510),
  (493583, 14513),
  (493988, 15082),
  (493988, 15067),
  (493602, 14474),
  (493602, 14481),
  (493273, 14796),
  (493273, 14779),
  (493551, 14564),
  (493551, 14575)]

theorem measured_minimum :
    (493552, 14458) ∈ measured ∧
    ∀ r ∈ measured, 569379 ≤ cost r := by
  exact minimum measured (493552, 14458) (by decide) (by decide)

end Association

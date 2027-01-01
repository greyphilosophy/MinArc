import Std
namespace OrbitPrices
-- Fixed recall, feature, partition, residual, weights, joint.
-- Each block is columns then rows, keys 0 then 87.
def charges : List (Nat × Nat) := [
  (493023, 14781),
  (493023, 14783),
  (493023, 14797),
  (493023, 14793),
  (493028, 14863),
  (493028, 14859),
  (493028, 14832),
  (493028, 14822),
  (493028, 14816),
  (493028, 14811),
  (493028, 14835),
  (493028, 14826),
  (493142, 14814),
  (493142, 14814),
  (493142, 14822),
  (493142, 14821),
  (493023, 14895),
  (493023, 14895),
  (493023, 14891),
  (493023, 14885),
  (493174, 15025),
  (493174, 15022),
  (493174, 15015),
  (493174, 15011)]
def totals := charges.map fun p =>
  p.1 + p.2 + (42267-4800) + 4573 + (18253-4) + 1080
theorem attained : totals.length = 6*2*2 ∧
    totals[0]? = some 569173 ∧
    totals.all (fun n => decide (569173 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569173 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2.2 n h)
end OrbitPrices

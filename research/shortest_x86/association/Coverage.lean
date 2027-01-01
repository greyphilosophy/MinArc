import Frontier
namespace Association.Frontier
-- Each triple is (mask, columns bytes, ordinary bytes).
def pairs : List (Nat × Nat × Nat) := [(0, 569452, 569445), (1, 569495, 569484), (2, 569421, 569438), (3, 569479, 569468), (4, 569379, 569397), (5, 569456, 569449), (6, 569371, 569386), (8, 569465, 569462), (9, 569562, 569569), (10, 569458, 569470), (12, 569500, 569497), (16, 570138, 570147), (31, 570424, 570439)]
def scheduled : List Nat := [20, 18, 24, 17, 7, 14, 11, 13, 22, 21, 26, 19, 28, 25, 15, 23, 30, 27, 29]
def measuredCosts := pairs.flatMap fun p => [p.2.1,p.2.2]
theorem coverage :
    pairs.length + scheduled.length = 32 ∧
    (List.range 32).all (fun m => (pairs.map Prod.fst ++ scheduled).contains m) = true ∧
    (List.range 32).all (fun m => scheduled.contains m ==
      !(pairs.map Prod.fst).contains m) = true := by decide
theorem bestMeasured :
    569371 ∈ measuredCosts ∧
    measuredCosts.all (fun c => decide (569371 ≤ c)) = true := by decide
def measuredPrice (m : Nat) : Option Int := do
  let p ← pairs.find? (fun p => p.1 == m)
  return Int.ofNat (min p.2.1 p.2.2)
def measuredInteraction (base left right both : Nat) : Option Int := do
  return interaction (← measuredPrice base) (← measuredPrice left)
    (← measuredPrice right) (← measuredPrice both)
theorem interaction_0_1_2 :
    measuredInteraction 0 1 2 3 = some (-8) := by decide
theorem interaction_0_1_4 :
    measuredInteraction 0 1 4 5 = some (-31) := by decide
theorem interaction_0_1_8 :
    measuredInteraction 0 1 8 9 = some (-61) := by decide
theorem interaction_0_2_4 :
    measuredInteraction 0 2 4 6 = some (-16) := by decide
theorem interaction_0_2_8 :
    measuredInteraction 0 2 8 10 = some (-20) := by decide
theorem interaction_0_4_8 :
    measuredInteraction 0 4 8 12 = some (-101) := by decide
end Association.Frontier

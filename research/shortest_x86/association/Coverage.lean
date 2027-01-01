import Frontier
namespace Association.Frontier
-- Each triple is (mask, columns bytes, ordinary bytes).
def pairs : List (Nat × Nat × Nat) := [(0, 569452, 569445), (1, 569495, 569484), (2, 569421, 569438), (4, 569379, 569397), (6, 569371, 569386), (8, 569465, 569462), (16, 570138, 570147), (31, 570424, 570439)]
def scheduled : List Nat := [12, 5, 10, 3, 9, 20, 18, 24, 17, 14, 7, 13, 11, 22, 28, 21, 26, 19, 25, 15, 30, 23, 29, 27]
def measuredCosts := pairs.flatMap fun p => [p.2.1,p.2.2]
theorem coverage :
    pairs.length + scheduled.length = 32 ∧
    (List.range 32).all (fun m => (pairs.map Prod.fst ++ scheduled).contains m) = true ∧
    (List.range 32).all (fun m => scheduled.contains m ==
      !(pairs.map Prod.fst).contains m) = true := by decide
theorem bestMeasured :
    569371 ∈ measuredCosts ∧
    measuredCosts.all (fun c => decide (569371 ≤ c)) = true := by decide
end Association.Frontier

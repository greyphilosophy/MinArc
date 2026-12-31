namespace Learning
def prices : List (Nat × Nat) := [(493731, 14399), (493731, 14420), (493736, 14466), (493736, 14467), (493758, 14438), (493758, 14451), (494272, 14451), (494272, 14450), (493708, 14473), (493708, 14484), (493780, 14471), (493780, 14469), (493783, 14485), (493783, 14475), (493776, 14445), (493776, 14446), (493722, 14454), (493722, 14459), (494158, 14722), (494158, 14725)]
def size (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem attained : prices.length = 20 ∧ 569499 ∈ prices.map size ∧
    prices.all (fun x => decide (569499 ≤ size x)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ prices) : 569499 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2.2 x h)
end Learning

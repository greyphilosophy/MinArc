namespace FoldLoss
-- PLANS order, columns first within each pair. Actual measurements are premises.
def prices : List (Nat × Nat) := [(493661, 14415), (493661, 14429), (493659, 14512), (493659, 14530), (493659, 14509), (493659, 14527), (493798, 14410), (493798, 14415), (493798, 14411), (493798, 14403), (493676, 14445), (493676, 14431), (493691, 14445), (493691, 14454), (493770, 14433), (493770, 14435), (493908, 14413), (493908, 14425), (493773, 14416), (493773, 14413), (494089, 14415), (494089, 14403), (493661, 14445), (493661, 14434)]
def total (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem measured : prices.length = 24 ∧ 569445 ∈ prices.map total ∧
    prices.all (fun p => decide (569445 ≤ total p)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ prices) : 569445 ≤ total x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x h)
end FoldLoss

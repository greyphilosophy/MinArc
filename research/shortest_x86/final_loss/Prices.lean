namespace FinalLoss
def cross : List Nat := [493661, 493716, 493738, 493741, 493794, 493681, 493727, 493665, 493659, 493710, 493659, 493660, 493684, 493673, 493673, 493661, 493660, 493664, 493660, 493660, 493662, 493660, 493661, 493739, 493751, 493752, 493794, 493681, 493730, 493664, 493659, 493711, 493659, 493660]
theorem crossMinimum : cross.length = 34 ∧ 493659 ∈ cross ∧
    cross.all (fun k => decide (493659 ≤ k)) = true := by decide

-- Shared then cross, screen order and columns first in each pair.
def images : List (Nat × Nat) := [(493731, 14399), (493731, 14420), (493729, 14530), (493729, 14538), (493729, 14611), (493729, 14601), (493661, 14415), (493661, 14429), (493659, 14536), (493659, 14539), (493659, 14536), (493659, 14539), (493659, 14587), (493659, 14609), (493659, 14587), (493659, 14609)]
def total (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem certificate : images.length = 16 ∧ 569445 ∈ images.map total ∧
    images.all (fun x => decide (569445 ≤ total x)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ images) : 569445 ≤ total x :=
  of_decide_eq_true (List.all_eq_true.mp certificate.2.2 x h)
end FinalLoss

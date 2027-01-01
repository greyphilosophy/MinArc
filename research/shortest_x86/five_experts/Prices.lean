import FiveExperts
namespace FiveExperts
def measured : List (Nat × Nat) := [
  (493456, 14457),
  (493456, 14458),
  (493456, 14457),
  (493456, 14453),
  (493718, 14541),
  (493718, 14536),
  (493718, 14552),
  (493718, 14549),
  (493588, 14610),
  (493588, 14608),
  (493588, 14595),
  (493588, 14589),
  (493873, 14483),
  (493873, 14480),
  (493873, 14486),
  (493873, 14479),
  (493023, 14781),
  (493023, 14783),
  (493023, 14797),
  (493023, 14793),
  (493597, 14526),
  (493597, 14524),
  (493597, 14534),
  (493597, 14531),
  (494114, 15031),
  (494114, 15029),
  (494114, 15031),
  (494114, 15028)]
def prices := measured.map fun x => price x.1 x.2
theorem attained : prices.length = 28 ∧ 569173 ∈ prices ∧
    prices.all (fun n => decide (569173 ≤ n)) = true := by decide
theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : 569173 ≤ price x.1 x.2 := by
  have e : price x.1 x.2 ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp attained.2.2 _ e)
end FiveExperts

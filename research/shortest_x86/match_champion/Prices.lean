import Passage
namespace MinArc.Passage

def measured : List (Plan × Nat × Nat) := [
  (⟨3, 0, 16, 1⟩, (493722, 15181)),
  (⟨3, 0, 16, 2⟩, (493738, 15201)),
  (⟨3, 0, 19, 1⟩, (493742, 15176)),
  (⟨3, 0, 19, 2⟩, (493747, 15196)),
  (⟨3, 2, 16, 1⟩, (493270, 15185)),
  (⟨3, 2, 16, 2⟩, (493311, 15216)),
  (⟨3, 2, 19, 1⟩, (493283, 15182)),
  (⟨3, 2, 19, 2⟩, (493320, 15215)),
  (⟨5, 0, 16, 1⟩, (493466, 15163)),
  (⟨5, 0, 16, 2⟩, (493515, 15207)),
  (⟨5, 0, 19, 1⟩, (493565, 15166)),
  (⟨5, 0, 19, 2⟩, (493579, 15200)),
  (⟨5, 2, 16, 1⟩, (493211, 15168)),
  (⟨5, 2, 16, 2⟩, (493239, 15202)),
  (⟨5, 2, 19, 1⟩, (493248, 15160)),
  (⟨5, 2, 19, 2⟩, (493269, 15207)),
  (⟨3, 0, 19, 2⟩, (493246, 15016)),
  (⟨5, 2, 16, 1⟩, (493022, 15004))]
def prices := ((493002, 14768) :: measured.map Prod.snd).map fun p => charge p.1 p.2

theorem coverage : (measured.take 16).map Prod.fst = plans ∧ measured.length = 18 := by decide
theorem guided : (measured.map Prod.fst)[17]? = (measured.map Prod.fst)[12]? ∧
    12 < 16 ∧ prices[13]? = some 569748 ∧
    ((prices.drop 1).take 16).all (fun x => decide (569748 ≤ x)) = true ∧
    569748 ∈ (prices.drop 1).take 16 := by decide
theorem winner : prices[0]? = some 569139 ∧
    prices.all (fun x => decide (569139 ≤ x)) = true := by decide
theorem minimum (x : Nat) (h : x ∈ prices) : 569139 ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp winner.2 x h)
end MinArc.Passage

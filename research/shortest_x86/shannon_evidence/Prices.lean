import Init

namespace ShannonPrices

def rows : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495556, 13278), (495556, 13291), (495553, 13285), (495553, 13291), (495527, 13632), (495527, 13647), (495553, 13282), (495553, 13296)]

def cost (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : rows.length = 10 ∧ 570198 ∈ rows.map cost ∧
    rows.all (fun p => decide (570198 ≤ cost p)) = true := by decide

theorem minimum (p : Nat × Nat) (h : p ∈ rows) : 570198 ≤ cost p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p h)

end ShannonPrices

import Init

namespace ShannonPrices

def rows : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495556, 13278), (495556, 13291), (495553, 13285), (495553, 13291), (495527, 13632), (495527, 13647), (495553, 13282), (495553, 13296), (495556, 13290), (495556, 13292), (495556, 13291), (495556, 13290), (495557, 13296), (495557, 13292), (495553, 13295), (495553, 13294), (495557, 13296), (495557, 13293), (495552, 13292), (495552, 13291)]

def cost (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : rows.length = 22 ∧ 570198 ∈ rows.map cost ∧
    rows.all (fun p => decide (570198 ≤ cost p)) = true := by decide

theorem minimum (p : Nat × Nat) (h : p ∈ rows) : 570198 ≤ cost p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p h)

end ShannonPrices

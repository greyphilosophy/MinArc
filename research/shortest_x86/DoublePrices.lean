import Init

namespace DoublePrices

def sizes : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495557, 13377), (495557, 13393), (495557, 13391), (495557, 13407), (495557, 13388), (495557, 13405), (495557, 13391), (495557, 13407), (495557, 13388), (495557, 13405), (495557, 13411), (495557, 13401), (495557, 13413), (495557, 13443), (495557, 13416), (495557, 13439), (495557, 13410), (495557, 13434), (495557, 13440), (495557, 13443), (495557, 13438), (495557, 13461), (493761, 14449)]

def price (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : sizes.length = 25 ∧ 569579 ∈ sizes.map price ∧
    sizes.all (fun p => decide (569579 ≤ price p)) = true := by decide

theorem lower (p : Nat × Nat) (hp : p ∈ sizes) : 569579 ≤ price p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p hp)

theorem localMinimum : 570198 ∈ (sizes.take 24).map price ∧
    (sizes.take 24).all (fun p => decide (570198 ≤ price p)) = true := by decide

end DoublePrices

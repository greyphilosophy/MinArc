import Init

namespace QuantPrices

def pairs : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (496790, 13332), (496790, 13349), (496791, 13342), (496791, 13353), (496791, 13333), (496791, 13353), (496581, 13346), (496581, 13356), (496581, 13345), (496581, 13358), (495670, 13351), (495670, 13364), (495654, 13375), (495654, 13372), (495654, 13372), (495654, 13376), (495657, 13375), (495657, 13372), (495657, 13370), (495657, 13377)]

def price (x : Nat × Nat) := x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : pairs.length = 22 ∧ 570198 ∈ pairs.map price ∧
    pairs.all (fun p => decide (570198 ≤ price p)) = true := by decide

theorem lower (p : Nat × Nat) (hp : p ∈ pairs) : 570198 ≤ price p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p hp)

end QuantPrices

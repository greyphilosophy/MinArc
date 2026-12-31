import Init

namespace RecurrencePrices

def pairs : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495559, 13428), (495559, 13449), (495559, 13426), (495559, 13449), (495559, 13428), (495559, 13449), (495584, 13281), (495584, 13292), (495584, 13281), (495584, 13291)]

def price (x : Nat × Nat) := x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : pairs.length = 12 ∧ 570198 ∈ pairs.map price ∧
    pairs.all (fun p => decide (570198 ≤ price p)) = true := by decide

theorem lower (p : Nat × Nat) (hp : p ∈ pairs) : 570198 ≤ price p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p hp)

end RecurrencePrices

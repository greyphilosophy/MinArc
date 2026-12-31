import Suffix

namespace GuildPrice

def prices : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495564, 13342), (495564, 13359), (495559, 13362), (495559, 13364), (495562, 13385), (495562, 13409), (495562, 13387), (495562, 13404)]

def size (pair : Nat × Nat) :=
  pair.1 + pair.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem certified : prices.length = 10 ∧
    570198 ∈ prices.map size ∧
    prices.all (fun x => decide (570198 ≤ size x)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : 570198 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp certified.2.2 x hx)

end GuildPrice

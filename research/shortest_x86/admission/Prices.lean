import Std

namespace Admission
def prices : List (Nat × Nat) := [(493661, 14419), (493661, 14426), (493647, 14477), (493647, 14487), (493697, 14494), (493697, 14510), (493719, 14480), (493719, 14501)]
def size (p : Nat × Nat) := 42267 + 19102 + p.1 + p.2
theorem checked : prices.length = 8 ∧ 569449 ∈ prices.map size ∧
    prices.all (fun p => decide (569449 ≤ size p)) = true := by decide +kernel

theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : 569449 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp checked.2.2 x hx)
end Admission

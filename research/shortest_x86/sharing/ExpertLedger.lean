import Experts
open CausalExperts

def prices : List (Nat × Nat) := [(496323, 13233), (496323, 13247), (496319, 13261), (496319, 13256), (496379, 13266), (496379, 13268), (496562, 13246), (496562, 13236), (496332, 13237), (496332, 13249), (496599, 13315), (496599, 13316)]

theorem measured_minimum : prices.length = 12 ∧
    571239 ∈ prices.map cost ∧
    prices.all (fun p => decide (571239 ≤ cost p)) = true := by decide +kernel

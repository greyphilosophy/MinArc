import Std

namespace ShortestX86.Comparison

def select (prior candidate : Nat) :=
  if candidate < prior then candidate else prior

theorem retain (prior candidate : Nat) :
    select prior candidate ≤ prior ∧ select prior candidate ≤ candidate := by
  unfold select
  split <;> omega

theorem joint {prior best : Nat} {old fresh : List Nat}
    (a : prior ∈ old) (b : best ∈ fresh)
    (h : ∀ x ∈ old, prior ≤ x) (g : ∀ x ∈ fresh, best ≤ x) :
    select prior best ∈ old ++ fresh ∧
    ∀ x ∈ old ++ fresh, select prior best ≤ x := by
  constructor
  · unfold select
    split <;> simp [a,b]
  · intro x hx
    rcases List.mem_append.mp hx with m | m
    · exact Nat.le_trans (retain prior best).1 (h x m)
    · exact Nat.le_trans (retain prior best).2 (g x m)

theorem ties (n : Nat) : select n n = n := by simp [select]

end ShortestX86.Comparison

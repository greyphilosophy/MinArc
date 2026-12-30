import Std

namespace ShortestX86

-- "works" includes the fixed output contract and execution budget.
variable {P : Type} (cost : P → Nat) (works : P → Prop)

def Closed (k : Nat) := ∀ p, cost p < k → ¬ works p

theorem advance (k : Nat) (prev : Closed cost works k)
    (exhausted : ∀ p, cost p = k → ¬ works p) :
    Closed cost works (k+1) := by
  intro p h
  by_cases e : cost p = k
  · exact exhausted p e
  · exact prev p (by omega)

theorem minimum (p : P) (ok : works p) (h : Closed cost works (cost p)) :
    works p ∧ ∀ q, works q → cost p ≤ cost q := by
  refine ⟨ok, ?_⟩
  intro q hq
  exact Nat.le_of_not_gt (fun lt => h q lt hq)

def prefer (a b : P) := if cost b < cost a then b else a

theorem nonRegression (a b : P) (ha : works a) (hb : works b) :
    works (prefer cost a b) ∧ cost (prefer cost a b) ≤ cost a := by
  unfold prefer
  split
  · exact ⟨hb, by omega⟩
  · exact ⟨ha, Nat.le_refl _⟩

-- Each step either returns a result or yields a new state.
def bounded {S R : Type} (step : S → Sum R S) : Nat → S → Option R
  | 0, _ => none
  | n+1, s => match step s with
    | .inl r => some r
    | .inr t => bounded step n t

theorem moreFuel {S R : Type} (step : S → Sum R S) (n extra : Nat)
    (s : S) (r : R) (ok : bounded step n s = some r) :
    bounded step (n+extra) s = some r := by
  induction n generalizing s with
  | zero => simp [bounded] at ok
  | succ n ih =>
    rw [Nat.succ_add]
    cases h : step s with
    | inl v => simpa [bounded,h] using ok
    | inr t => simp [bounded,h] at ok ⊢; exact ih t ok

end ShortestX86

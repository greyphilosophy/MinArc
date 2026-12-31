import Init

namespace MinArc.Optimality

-- The predicate fixes the target, admissible programs and execution contract.
-- Cost must count the entire program under that same contract.
structure Universe (P : Type) where
  succeeds : P → Prop
  cost : P → Nat

variable {P : Type} (u : Universe P)

def Upper (n : Nat) := ∃ p, u.succeeds p ∧ u.cost p = n
def Lower (n : Nat) := ∀ p, u.succeeds p → n ≤ u.cost p
def CertifiedMinimum (n : Nat) := Upper u n ∧ Lower u n

theorem close {lo hi : Nat} (witness : Upper u hi) (bound : Lower u lo)
    (same : lo = hi) : CertifiedMinimum u hi :=
  ⟨witness, same ▸ bound⟩

theorem gap {lo hi : Nat} (witness : Upper u hi) (bound : Lower u lo) :
    lo + (hi - lo) = hi := by
  obtain ⟨p, valid, price⟩ := witness
  have := bound p valid
  omega

-- Every cheaper candidate must be covered. Each covered candidate must
-- either have failed evaluation or belong to a soundly excluded family.
theorem exclusion (n : Nat) (failed pruned : P → Prop)
    (coverage : ∀ p, u.cost p < n → failed p ∨ pruned p)
    (checked : ∀ p, failed p → ¬u.succeeds p)
    (sound : ∀ p, pruned p → ¬u.succeeds p) : Lower u n := by
  intro p valid
  apply Nat.le_of_not_gt
  intro cheaper
  exact (coverage p cheaper).elim (fun h => checked p h valid) (fun h => sound p h valid)

-- Regression: a price list can have a best entry while a cheaper program exists.
example : (∀ n ∈ [698904, 699168], 698904 ≤ n) ∧
    ¬ CertifiedMinimum (P := Nat) ⟨fun n => n ∈ [698472,698904,699168], id⟩ 698904 := by
  constructor
  · simp
  · intro h
    have bad : 698904 ≤ 698472 := h.2 698472 (by simp)
    omega

end MinArc.Optimality

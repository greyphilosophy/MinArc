import Std
namespace X86General

-- A price includes the V marker, every control and opcode, and the body.
def offer (prior proposed : Nat) := if proposed < prior then proposed else prior

theorem stable (prior proposed : Nat) (h : prior ≤ proposed) :
    offer prior proposed = prior := if_neg (Nat.not_lt.mpr h)

theorem frameBound (frame prior proposed : Nat) :
    frame + offer prior proposed ≤ frame + prior := by
  unfold offer
  split <;> omega

def price (frame : Nat) (choose : Nat → Nat → Nat) (rows : List (Nat × Nat)) :=
  (rows.map fun r => frame + choose r.1 r.2).sum

theorem archiveBound (header frame : Nat) (rows : List (Nat × Nat)) :
    header + price frame offer rows ≤ header + price frame (fun p _ => p) rows := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    have h := frameBound frame r.1 r.2
    simp only [price,List.map_cons,List.sum_cons] at ih ⊢
    omega

theorem exact {α β : Type} (decode : α → β) (size : α → Nat)
    (old alt : α) (raw : β) (before : decode old = raw) (checked : decode alt = raw) :
    decode (if size alt < size old then alt else old) = raw := by
  split <;> assumption
end X86General

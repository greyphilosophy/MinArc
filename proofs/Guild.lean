import Std

/- Per-window packet costs under the shared-decoder convention.
   Missing options leave the incumbent unchanged. -/
namespace MinArc.Guild

def consider (old : Nat) (trial : Option Nat) : Nat :=
  match trial with
  | none => old
  | some n => if n < old then n else old

theorem consider_le (old : Nat) (trial : Option Nat) :
    consider old trial ≤ old := by
  cases trial <;> simp [consider]
  split <;> omega

theorem extend_le (old : Nat) (trials : List (Option Nat)) :
    trials.foldl consider old ≤ old := by
  induction trials generalizing old with
  | nil => exact Nat.le_refl _
  | cons trial rest ih =>
    exact Nat.le_trans (ih (consider old trial)) (consider_le old trial)

end MinArc.Guild

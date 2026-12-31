import Init

namespace PaqContexts

-- Complete packet lengths include magic, size, checksum and AC termination.
def select (old trial : Nat) := if trial < old then trial else old

theorem nonincrease (frame old trial : Nat) :
    frame + select old trial ≤ frame + old := by
  unfold select
  split
  · exact Nat.add_le_add_left (Nat.le_of_lt (by assumption)) _
  · exact Nat.le_refl _

theorem retain (old trial : Nat) (h : old ≤ trial) : select old trial = old :=
  if_neg (Nat.not_lt_of_ge h)

theorem improve (old trial : Nat) (h : trial < old) : select old trial = trial :=
  if_pos h

end PaqContexts

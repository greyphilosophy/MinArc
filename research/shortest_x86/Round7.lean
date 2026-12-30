import Std

namespace Backoff

-- The binary probability tree carries all mass to the root. Each pair
-- splits it into even (zero) and odd (one) children.
theorem split (negative positive : Nat) :
    4096*positive/(negative+positive) ≤ 4096 := by
  apply Nat.div_le_of_le_mul
  omega

theorem children (pref : Nat) (h : pref < 256) (b : Fin 2) :
    2*pref+b.val < 512 := by omega

-- Exact unnormalized child weights sum to their parent before rounding.
theorem conserve (observed escaped remaining : Nat) :
    observed*remaining + escaped*remaining = (observed+escaped)*remaining :=
  (Nat.add_mul ..).symm

-- A byte creates at most one trie node per active order. Root is at zero.
theorem allocation (depth bytes used added : Nat) (hb : bytes < 2252812)
    (hu : used ≤ bytes*(depth+1)) (ha : added ≤ depth+1) :
    used+added < 1+2252812*(depth+1) := by
  have hi := Nat.mul_le_mul_right (depth+1) hb
  rw [Nat.succ_mul] at hi
  omega

theorem forecastCount : 2252812*8=18022496 := by decide
theorem family : 1+3*2*2*2=25 := by decide
end Backoff

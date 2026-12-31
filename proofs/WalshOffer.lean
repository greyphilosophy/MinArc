import Std

namespace MinArc.WalshOffer

-- A complete MNW1 file has a 48-byte header, one-byte mask and four-byte
-- final range endpoint in addition to the emitted renormalization bytes.
def price (body : Nat) := 48 + 1 + body + 4

def choose (prior body : Nat) (exact : Bool) : Nat :=
  if exact && decide (price body < prior) then price body else prior

theorem nonregression (prior body : Nat) (exact : Bool) :
    choose prior body exact ≤ prior := by
  unfold choose
  split
  · rename_i h
    simp at h
    omega
  · exact Nat.le_refl _

theorem noChange (p b : Nat) (e : Bool) (h : p ≤ price b ∨ e = false) :
    choose p b e = p := by
  rcases h with h|h
  · simp [choose,Nat.not_lt.mpr h]
  · simp [choose,h]

theorem win (p b : Nat) (h : price b < p) :
    choose p b true = price b ∧ choose p b true < p := by simp [choose,h]

-- No proposed variant gets credit before executable replay.
theorem foldNonregression (p : Nat) (xs : List (Nat × Bool)) :
    xs.foldl (fun n row => choose n row.1 row.2) p ≤ p := by
  induction xs generalizing p with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [List.foldl_cons]
    exact Nat.le_trans (ih _) (nonregression _ _ _)
end MinArc.WalshOffer

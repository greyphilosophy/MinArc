import Init

namespace Residual

-- The position in a column is (column, row). This does not require
-- padding the final row. Only cells with flat index below size are read.
def split (w i : Nat) := (i % w, i / w)
def flat (w : Nat) (p : Nat × Nat) := p.1 + w * p.2

theorem roundTrip (w i : Nat) : flat w (split w i) = i :=
  Nat.mod_add_div i w

theorem distinct (w i j : Nat) (h : split w i = split w j) : i = j := by
  calc
    i = flat w (split w i) := (roundTrip w i).symm
    _ = flat w (split w j) := by rw [h]
    _ = j := roundTrip w j

theorem cell (w i size : Nat) (hw : 0 < w) (hi : i < size) :
    (split w i).1 < w ∧ flat w (split w i) < size :=
  ⟨Nat.mod_lt _ hw, by rwa [roundTrip]⟩

-- Data-dependent features must use previously reconstructed bytes.
theorem causal (start i w : Nat) (hw : 1 < w) (h : start+w+1 ≤ i) :
    start ≤ i-(w+1) ∧ i-(w+1) < i ∧ i-w < i ∧ i-(w-1) < i := by
  omega

def residual (v prediction : Nat) := (v + 256 - prediction % 256) % 256

theorem restore (v prediction : Nat) (h : v < 256) :
    (residual v prediction + prediction % 256) % 256 = v := by
  unfold residual
  omega

-- A losing screen offers a new program without adding its own bytes to it.
def promote (screen parent incumbent candidate : Nat) :=
  if parent ≥ screen then min incumbent candidate else incumbent

theorem safe (s p b l : Nat) : promote s p b l ≤ b := by
  unfold promote
  split
  · exact Nat.min_le_left _ _
  · exact Nat.le_refl _

theorem rescue (s p b l : Nat) (loss : s ≤ p) (gain : l < b) :
    promote s p b l = l := by
  simp [promote, loss, Nat.min_eq_right (Nat.le_of_lt gain)]

end Residual

-- Each summand is packet plus all remaining ELF bytes, in ledger order.
theorem measuredResidualMinimum :
    min (695965 + 2939) (min (677587 + 3125) (min (679004 + 3268) ((682003 + 3101)))) = 680712 := by decide

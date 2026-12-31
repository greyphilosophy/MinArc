import Init

namespace ObjectContexts

-- The data region starts at a compiled offset. The previous complete
-- group and both of its leading fields are inside the decoded prefix.
theorem prior (start pos width : Nat) (w : 2 ≤ width) (ok : width ≤ pos) :
    let atPos := start + pos - pos % width
    start ≤ atPos - width ∧ atPos - width + 1 < start + pos := by
  have h : width ≤ pos - pos % width := by
    have d := Nat.mod_add_div pos width
    have q : 1 ≤ pos / width := (Nat.le_div_iff_mul_le (by omega)).mpr (by omega)
    have m := Nat.mul_le_mul_left width q
    omega
  omega

theorem lanes (pos width : Nat) (w : 2 ≤ width) :
    pos % width < width ∧ pos % width + width * (pos / width) = pos := by
  exact ⟨Nat.mod_lt _ (by omega), Nat.mod_add_div _ _⟩

-- Modular target arithmetic depends only on a decoded field and position.
theorem relative (a b : Nat) : (a+b)%65536 < 65536 := Nat.mod_lt _ (by decide)

def exchange {α : Type} (p : α × α) := (p.2,p.1)
theorem preserve {α : Type} (feature matchScore : α) :
    (exchange (feature,matchScore)).1 = matchScore ∧
    exchange (exchange (feature,matchScore)) = (feature,matchScore) := by
  exact ⟨rfl,rfl⟩

end ObjectContexts

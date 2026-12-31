namespace Overlap

-- In units of 1/65536. Each optional singleton consumes one slot.
-- An unavailable continuation returns its slot to the full set.
def slot (p : Nat) : Option Bool → Nat
  | none => p
  | some true => 4096
  | some false => 0

def mass (p : Nat) (a b : Option Bool) :=
  14*p + slot p a + slot p b

def coded (p : Nat) (a b : Option Bool) :=
  (mass p a b + 8) / 16

-- The C reader starts at 16*p and adds one signed correction per slot.
-- Bits from inactive slots contribute zero correction.
theorem corrections (p : Nat) (a b : Option Bool) :
    (mass p a b : Int) = 16*(p : Int) + ((slot p a : Int) - p) +
        ((slot p b : Int) - p) := by
  unfold mass
  omega

theorem complement (p : Nat) (h : p ≤ 4096) (a : Option Bool) :
    slot p a + slot (4096-p) (a.map Bool.not) = 4096 := by
  cases a with
  | none => simp [slot]; omega
  | some v => cases v <;> rfl

theorem normalized (p : Nat) (h : p ≤ 4096) (a b : Option Bool) :
    mass p a b + mass (4096-p) (a.map Bool.not) (b.map Bool.not) = 65536 := by
  have ha := complement p h a
  have hb := complement p h b
  unfold mass
  omega

theorem overlapGain (p : Nat) (b : Option Bool) :
    mass p (some true) b ≥ 14*p + 4096 := by
  simp [mass, slot]

theorem safe (p : Nat) (lo : 1 ≤ p) (hi : p ≤ 4095) (a b : Option Bool) :
    1 ≤ coded p a b ∧ coded p a b ≤ 4095 := by
  have h := normalized p (by omega) a b
  unfold coded
  unfold mass at h ⊢
  omega

theorem rounding (p : Nat) (a b : Option Bool) :
    16 * coded p a b ≤ mass p a b + 8 ∧
    mass p a b ≤ 16 * coded p a b + 7 := by
  unfold coded
  omega

theorem unchanged (p : Nat) : coded p none none = p := by
  simp only [coded, mass, slot]
  omega

theorem noRegression (base a b both : Nat) :
    min base (min a (min b both)) ≤ base := Nat.min_le_left _ _

end Overlap

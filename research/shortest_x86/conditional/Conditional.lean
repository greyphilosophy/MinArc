import Std
namespace Conditional

-- With a fixed visible context a pure cell needs no coded outcome.
def restore (forced : Option Bool) (residual : Bool) := forced.getD residual

theorem decomposition (a : Option Bool) (y : Bool)
    (sound : ∀ v, a = some v → v = y) : restore a y = y := by
  cases a with
  | none => rfl
  | some v => exact sound v rfl

-- A conflicting pair for every coordinate forces the entire address.
theorem required {X K A : Type} (label : X → A) (get : X → K)
    (usesBit : Nat → Prop) (f : K → A) (valid : ∀ x, f (get x) = label x)
    (pairs : ∀ i, i < 12 → ∃ x y, label x ≠ label y ∧ (¬ usesBit i → get x = get y)) :
    ∀ i, i < 12 → usesBit i := by
  intro i hi
  obtain ⟨x,y,ne,eq⟩ := pairs i hi
  apply Classical.byContradiction
  intro h
  exact ne ((valid x).symm.trans ((congrArg f (eq h)).trans (valid y)))

-- Small confidence corrections are symmetric and remain in the 15-bit range.
def adjust (p d : Nat) := if p < 16384 then p+d else p-d

theorem correction (p d : Nat) (hp : p < 32768) (hd : d ≤ 16) :
    adjust p d < 32768 ∧ adjust (32767-p) d = 32767-adjust p d := by
  unfold adjust
  split <;> split <;> omega

-- Shared intermediate. An exact dyadic scale can be moved across the
-- product if both scales cancel. Binary rounding is checked externally.
theorem reuse (r c s t : Nat) : (r*s)*(c*t) = (r*c)*(s*t) := by
  ac_rfl

theorem lowerBound (fixed residual incumbent : Nat)
    (h : incumbent ≤ fixed) : incumbent ≤ fixed+residual := by omega

theorem noImprovement (prior newReader oldReader saved : Nat)
    (h : saved ≤ newReader - oldReader) (g : oldReader ≤ newReader) :
    prior+oldReader ≤ prior+newReader-saved := by omega
end Conditional

namespace Conditional

-- Both the coder and the reader run the same transition, including for omitted bits.
def replay {S : Type} (step : S → Bool → S) (s : S) : List Bool → S
  | [] => s
  | b :: bs => replay step (step s b) bs

theorem sameState {S : Type} (left right : S → Bool → S)
    (agree : ∀ s b, left s b = right s b) (s : S) (bits : List Bool) :
    replay left s bits = replay right s bits := by
  induction bits generalizing s with
  | nil => rfl
  | cons b bs ih => simp only [replay, agree, ih]

-- A fixed-width address retaining all twelve bits has at least this many entries.
theorem tableFloor (bits : Nat) (forced : 12 ≤ bits) :
    1024 ≤ 2 * 2^bits / 8 := by
  have h : 2^12 ≤ (2:Nat)^bits := Nat.pow_le_pow_right (by decide) forced
  omega

-- Price the shared reader and stream as a compatible pair.
theorem joint (fixed r₁ r₂ m₁ m₂ : Nat) :
    fixed + r₁ + m₁ < fixed + r₂ + m₂ ↔ r₁ + m₁ < r₂ + m₂ := by omega

end Conditional

namespace Conditional
-- The third residual rule decreases the smaller tail up to four units.
def sharpen (p : Nat) : Nat :=
  if 1 ≤ p ∧ p ≤ 4 then p - 1 else
  if 32763 ≤ p ∧ p ≤ 32766 then p + 1 else p

theorem sharpenSafe (p : Nat) (hp : p < 32768) :
    sharpen p < 32768 ∧ sharpen (32767-p) = 32767-sharpen p := by
  unfold sharpen
  repeat' first | split | omega

-- Characterize the change of scale with integer numerators at a shared denominator.
theorem sameProduct (r c r' c' scale : Nat)
    (row : r' = r * scale) (col : c = c' * scale) : r' * c' = r * c := by
  rw [row, col]
  ac_rfl

-- The cost floor applies to all continuations that share a given address.
theorem contextBound {X : Type} (key : X → Nat) (floor : Nat → Nat)
    (cost : X → Nat) (valid : ∀ x, floor (key x) ≤ cost x)
    (k incumbent : Nat) (closed : incumbent ≤ floor k) :
    ∀ x, key x = k → incumbent ≤ cost x := by
  intro x hx
  exact Nat.le_trans (by rw [hx]; exact closed) (valid x)

end Conditional

namespace Conditional
-- A relaxation can combine minima from two different members of the family.
theorem familyFloor (fixed reader stream minPrefix minStream : Nat)
    (hp : minPrefix ≤ reader) (hs : minStream ≤ stream) :
    fixed + minPrefix + minStream ≤ fixed + reader + stream := by omega
end Conditional

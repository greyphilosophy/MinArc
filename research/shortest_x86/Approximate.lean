import Std

namespace Approximate

-- A failed exact byte match can still agree at all but one bit.
def one (d : BitVec 8) : Prop := d ≠ 0 ∧ (d &&& (d-1)) = 0

theorem one_iff (d : BitVec 8) : one d ↔
    d = 1 ∨ d = 2 ∨ d = 4 ∨ d = 8 ∨ d = 16 ∨ d = 32 ∨ d = 64 ∨ d = 128 := by
  unfold one
  bv_decide

theorem xor_recover (x prediction : BitVec 8) :
    prediction ^^^ (x ^^^ prediction) = x := by bv_decide

-- At a byte boundary the original matcher is about to overwrite its pointer.
-- Delay the pointer and the length recorded at its anchor together.
abbrev Ref := Nat × Nat
def advance (s : Ref × Ref) (previous : Ref) : Ref × Ref := (s.2,previous)

theorem delay (s : Ref × Ref) (x y : Ref) : (advance (advance s x) y).1 = x := rfl

inductive Edit where | substitution | insertion | deletion

def offset : Edit → Nat
  | .substitution => 2
  | .insertion => 1
  | .deletion => 3

-- The two observed symbols follow the anchor. Offsets count how
-- many source symbols have been consumed at the end of that pair.
def aligned (e : Edit) (a b x y z : UInt8) : Prop :=
  match e with
  | .substitution => (a = x ∧ b ≠ y) ∨ (a ≠ x ∧ b = y)
  | .insertion => a ≠ x ∧ b = x
  | .deletion => a = x ∧ b ≠ y ∧ b = z

def selectEdit (policy : Nat) (a b x y z : UInt8) : Option Edit :=
  if (policy = 5 ∨ policy = 6) ∧ a = x ∧ b ≠ y ∧ b = z then some .deletion
  else if (policy = 4 ∨ policy = 6) ∧ a ≠ x ∧ b = x then some .insertion
  else if (policy = 3 ∨ policy = 6) ∧ (decide (a=x) != decide (b=y)) then some .substitution
  else none

theorem recognized (policy : Nat) (a b x y z : UInt8) (e : Edit)
    (h : selectEdit policy a b x y z = some e) : aligned e a b x y z := by
  unfold selectEdit at h
  split at h
  · rename_i ok
    cases h
    exact ok.2
  · split at h
    · rename_i ok
      cases h
      exact ok.2
    · split at h
      · cases h
        by_cases ha : a = x <;> by_cases hb : b = y <;> simp_all [aligned]
      · contradiction

theorem causal (e : Edit) (j pos : Nat) (past : j + 3 < pos) :
    j + offset e < pos := by cases e <;> simp only [offset] <;> omega

theorem product (p : Nat) (hp : p ≤ 4095) : p*(4095-p) < 2^32 := by
  have h := Nat.mul_le_mul hp (show 4095-p ≤ 4095 by omega)
  omega

-- All tested divisors are powers of two from 2^15 through 2^23.
theorem range (p divisor : Nat) (hp : p ≤ 4095) (hd : 32768 ≤ divisor) :
    let step := p*(4095-p)/divisor
    step ≤ p ∧ p + step ≤ 4095 := by
  have h : p*(4095-p)/divisor ≤ p*(4095-p)/32768 := Nat.div_le_div_left hd (by decide)
  have a := Nat.mul_le_mul_left p (show 4095-p ≤ 4095 by omega)
  have b := Nat.mul_le_mul_right (4095-p) hp
  dsimp
  omega

-- Both parties update the same state only after the bit is known.
theorem synchronized {S : Type} (step : S → Bool → S) (forecast : S → Nat)
    (read : Nat → Bool → Bool) (ok : ∀ s y, read (forecast s) y = y)
    (s : S) (ys : List Bool) :
    ys.foldl (fun a y => step a (read (forecast a) y)) s = ys.foldl step s := by
  simp [ok]

end Approximate

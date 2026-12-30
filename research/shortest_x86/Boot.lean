import Std

namespace Boot

-- Complete file size. The 4,800 header bytes of geo travel in packed.
def cost (digits packed : Nat) :=
  1117 + digits + packed + 37783 + 497190 + 5702 + 18275

def best (old : Nat) : List Nat → Nat
  | [] => old
  | x :: xs => min x (best old xs)

theorem retained (old : Nat) (xs : List Nat) : best old xs ≤ old := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (Nat.min_le_right _ _) ih

theorem smallest (old n : Nat) (xs : List Nat) (h : n ∈ xs) :
    best old xs ≤ n := by
  induction xs with
  | nil => simp at h
  | cons x xs ih =>
    rcases List.mem_cons.mp h with rfl | hs
    · exact Nat.min_le_left _ _
    · exact Nat.le_trans (Nat.min_le_right _ _) (ih hs)

theorem attained (old : Nat) (xs : List Nat) : best old xs ∈ old :: xs := by
  induction xs with
  | nil => simp [best]
  | cons x xs ih =>
    simp only [best]
    by_cases h : x ≤ best old xs
    · rw [Nat.min_eq_left h]; simp
    · rw [Nat.min_eq_right (by omega)]
      simp at ih ⊢
      exact ih.imp_right Or.inr

-- One arithmetic split. The maximum intermediate product fits in 48 bits.
theorem product (span p : Nat) (h : span < 2^32) (q : p < 65536) :
    span*p < 2^48 := by
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul (Nat.le_of_lt h) (show p ≤ 65535 by omega))
    (by decide)
theorem cut (l h p : Nat) (a : l < h) (b : p < 65536) :
    l ≤ l + (h-l)*p/65536 ∧ l + (h-l)*p/65536 < h := by
  have hmul := Nat.mul_lt_mul_of_pos_left b (show 0 < h-l by omega)
  omega

-- Reversing the normalized displacement after subtracting a common base.
theorem displacement (target base i : Int) :
    target - (base+i) + (base-5) = target - i - 5 := by omega

theorem compose {α β γ : Type} (unpack : α → β) (run : β → γ)
    (outer : α) (inner : β) (expected : γ)
    (h : unpack outer = inner) (ok : run inner = expected) :
    run (unpack outer) = expected := by rw [h, ok]

end Boot

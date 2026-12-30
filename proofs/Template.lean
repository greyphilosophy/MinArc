import proofs.Competition

namespace MinArc.Template

-- The predictor is the first byte in a row. Each following column
-- has a shared error byte. The patch is present only on a miss.
def patch (seed x t : UInt8) : Option UInt8 :=
  if seed ^^^ x = t then none else some (seed ^^^ x)

def restore (seed t : UInt8) (p : Option UInt8) : UInt8 :=
  seed ^^^ p.getD t

theorem roundtrip (seed x t : UInt8) : restore seed t (patch seed x t) = x := by
  unfold patch restore
  split
  · rename_i h
    rw [← h]
    simp [← UInt8.xor_assoc]
  · simp [← UInt8.xor_assoc]

def misses (xs : List UInt8) (t : UInt8) := xs.length - xs.count t

def Modal (xs : List UInt8) (t : UInt8) := ∀ a, xs.count a ≤ xs.count t

-- A fixed-width patch uses four bytes for position and one for the error.
def column (xs : List UInt8) (t : UInt8) := 1 + 5 * misses xs t

theorem modal_iff (xs : List UInt8) (t : UInt8) :
    Modal xs t ↔ ∀ a, column xs t ≤ column xs a := by
  unfold Modal column misses
  have ht := List.count_le_length (a := t) (l := xs)
  constructor
  · intro h a
    have := h a
    omega
  · intro h a
    have ha := List.count_le_length (a := a) (l := xs)
    have := h a
    omega

inductive Modes : List (List UInt8) → List UInt8 → Prop where
  | nil : Modes [] []
  | cons {x t xs ts} : Modal x t → Modes xs ts → Modes (x :: xs) (t :: ts)

theorem optimal_columns (xs : List (List UInt8)) (ts us : List UInt8)
    (ht : Modes xs ts) (hu : xs.length = us.length) :
    (List.zipWith column xs ts).sum ≤ (List.zipWith column xs us).sum := by
  induction ht generalizing us with
  | nil => simp
  | cons hm _ ih =>
    cases us with
    | nil => simp at hu
    | cons u us =>
      simp only [List.length_cons, Nat.succ.injEq] at hu
      exact Nat.add_le_add ((modal_iff _ _).mp hm u) (ih us hu)

-- Each cost includes its complete node encoding. Splits cost a tag and
-- a four-byte left length. The midpoint is determined by output length.
inductive Tree where
  | leaf (localBytes : Nat)
  | fork (localBytes : Nat) (left right : Tree)

def price : Tree → Nat
  | .leaf n => n
  | .fork n l r => min n (5 + price l + price r)

inductive Legal : Tree → Nat → Prop where
  | leaf (n) : Legal (.leaf n) n
  | whole (n l r) : Legal (.fork n l r) n
  | split {n l r a b} : Legal l a → Legal r b → Legal (.fork n l r) (5+a+b)

theorem least (t : Tree) : Legal t (price t) ∧ ∀ n, Legal t n → price t ≤ n := by
  constructor
  · induction t with
    | leaf n => exact .leaf n
    | fork n l r hl hr =>
      rw [price]
      rcases Nat.le_total n (5 + price l + price r) with h | h
      · rw [Nat.min_eq_left h]; exact .whole _ _ _
      · rw [Nat.min_eq_right h]; exact .split hl hr
  · intro n hn
    induction hn with
    | leaf => exact Nat.le_refl _
    | whole => exact Nat.min_le_left _ _
    | split _ _ ha hb =>
      exact Nat.le_trans (Nat.min_le_right _ _) (Nat.add_le_add (Nat.add_le_add_left ha _) hb)

theorem fallback (prior : Nat) (t : Tree) : min prior (price t) ≤ prior :=
  Nat.min_le_left _ _

#print axioms roundtrip
#print axioms modal_iff
#print axioms optimal_columns
#print axioms least
end MinArc.Template

namespace MinArc.Template

-- The native binary coder sends prediction XOR actual. Any other prediction
-- based on the same prior bits can also be used without losing invertibility.
theorem recover_bit (guess actual : Bool) : (guess ^^ (actual ^^ guess)) = actual := by
  cases guess <;> cases actual <;> rfl

def scale : Nat := 1073741824
def numerator (p errors : Nat) := errors * scale + 8 * p
def adjust (p correct errors : Nat) :=
  max 1 (min (scale-1) (numerator p errors / (8 + correct + errors)))

theorem in_range (p correct errors : Nat) :
    1 ≤ adjust p correct errors ∧ adjust p correct errors < scale := by
  unfold adjust scale
  omega

-- Exact threshold for a strict upward adjustment after integer quantization.
theorem raised (p correct errors : Nat) (lo : 1 ≤ p) (hi : p < scale-1) :
    p < adjust p correct errors ↔
    (p+1) * (8 + correct + errors) ≤ numerator p errors := by
  rw [← Nat.le_div_iff_mul_le (by omega : 0 < 8 + correct + errors)]
  unfold adjust
  omega

-- Neither size choice assumes that calibration always helps.
theorem choose_three (prior tree adaptive : Nat) :
    let result := min (min prior (1+tree)) (1+adaptive)
    (result = prior ∨ result = 1+tree ∨ result = 1+adaptive) ∧
    result ≤ prior ∧ result ≤ 1+tree ∧ result ≤ 1+adaptive := by
  dsimp
  omega

#print axioms raised
#print axioms choose_three
end MinArc.Template

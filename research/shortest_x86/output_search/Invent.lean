import Init

namespace Invent

inductive Op where
  | add | sub | xor | band | bor

def applyOp : Op → UInt8 → UInt8 → UInt8
  | .add => (· + ·)
  | .sub => (· - ·)
  | .xor => (· ^^^ ·)
  | .band => (· &&& ·)
  | .bor => (· ||| ·)

inductive Expr (w : Nat) where
  | tap (delay : Nat) (ok : 1 ≤ delay ∧ delay ≤ 2*w)
  | combine (op : Op) (a b : Expr w)

def eval {w : Nat} (x : Nat → UInt8) (i : Nat) : Expr w → UInt8
  | .tap d _ => x (i-d)
  | .combine op a b => applyOp op (eval x i a) (eval x i b)

-- Every synthesized operation agrees on two histories with the same local past.
theorem causal {w start i : Nat} (x y : Nat → UInt8) (e : Expr w)
    (bound : start + 2*w + 1 ≤ i)
    (past : ∀ j, start ≤ j → j < i → x j = y j) :
    eval x i e = eval y i e := by
  induction e with
  | tap d ok => exact past (i-d) (by omega) (by omega)
  | combine op a b ha hb => simp only [eval, ha, hb]

theorem lagSet (w d : Nat) (hw : 2 ≤ w)
    (h : d = 1 ∨ d = 2 ∨ d = w-1 ∨ d = w ∨ d = w+1 ∨ d = 2*w) :
    1 ≤ d ∧ d ≤ 2*w := by omega

def choose (a b : Nat) := if b < a then b else a

theorem bestMeasured (a b : Nat) :
    choose a b ≤ a ∧ choose a b ≤ b ∧ (choose a b = a ∨ choose a b = b) := by
  unfold choose
  split <;> omega

theorem three (a b c : Nat) :
    choose (choose a b) c = min (min a b) c := by
  unfold choose
  split <;> split <;> omega

end Invent

theorem measured :
    Invent.choose (Invent.choose (677587+3125) (677757+3195))
      (676713+3199) = 679912 := by decide

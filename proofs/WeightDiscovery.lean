import Std

/-! Bounds and selection for General's mode 15. Program bytes and terminated
    arithmetic lengths are the units of the search. -/
namespace WeightDiscovery

structure Config where
  rows : Fin 4
  width : Fin 4
  speed : Fin 4
  rule : Fin 4
  depth : Fin 4
  lengthCode : Fin 4

def layout (c : Config) : Nat :=
  c.rows.val + 4*c.width.val + 16*c.speed.val + 64*c.rule.val

def programByte (c : Config) : Nat := c.depth.val + 4*c.lengthCode.val

theorem fields (c : Config) :
    layout c < 256 ∧ layout c % 4 = c.rows.val ∧
    layout c / 4 % 4 = c.width.val ∧ layout c / 16 % 4 = c.speed.val ∧
    layout c / 64 = c.rule.val ∧ programByte c < 16 ∧
    programByte c % 4 = c.depth.val ∧ programByte c / 4 = c.lengthCode.val := by
  unfold layout programByte
  omega

def bytes (c : Config) := 5+c.lengthCode.val
theorem charged (c : Config) : 5 ≤ bytes c ∧ bytes c ≤ 8 := by
  unfold bytes
  omega

theorem indexBound (row columns slot : Nat) (hr : row < 4)
    (hc : columns ≤ 2048) (hs : slot < columns) :
    32 + row*columns + slot < 8224 := by
  have := Nat.mul_le_mul_right columns (show row ≤ 3 by omega)
  omega

-- A shared operation list consumes only causal features and the current
-- accumulator. Both sides use the same operation semantics.
abbrev Op := Fin 8
abbrev Eval := Nat → Nat → Op → Nat

def run (ev : Eval) (ops : List Op) (p h : Nat) : Nat → Nat
  | 0 => h
  | n+1 => run ev ops (p/2) (ops.foldl (ev p) h) n

def parent (p : Nat) : Nat → Nat
  | 0 => p
  | n+1 => parent (p/2) n

theorem composition (ev : Eval) (ops : List Op) (p h a b : Nat) :
    run ev ops p h (a+b) =
    run ev ops (parent p a) (run ev ops p h a) b := by
  induction a generalizing p h with
  | zero => simp [run,parent]
  | succ n ih =>
    simp only [Nat.succ_add, run, parent]
    exact ih _ _

-- Feedback from a screened prefix is replayed without resetting the
-- selected learner or terminating its arithmetic interval.
theorem replay {S E : Type} (f : S → E → S) (s : S) (head tail : List E) :
    (head ++ tail).foldl f s = tail.foldl f (head.foldl f s) :=
  List.foldl_append

structure Offer where
  config : Config
  arithmetic : Nat
def cost (o : Offer) := bytes o.config + o.arithmetic

def choose (old : Nat) (a b : Offer) := min old (min (cost a) (cost b))

theorem retained (old : Nat) (a b : Offer) :
    choose old a b ≤ old ∧ choose old a b ≤ cost a ∧ choose old a b ≤ cost b ∧
    (choose old a b < old ↔ cost a < old ∨ cost b < old) := by
  unfold choose
  omega

end WeightDiscovery

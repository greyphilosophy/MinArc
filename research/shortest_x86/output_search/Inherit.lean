import Init

namespace Inherit

inductive Tree where
  | tap (index : Nat)
  | node (op : UInt8 → UInt8 → UInt8) (left right : Tree)

def run (env : Nat → UInt8) : Tree → UInt8
  | .tap i => env i
  | .node op l r => op (run env l) (run env r)

-- A library stores trees relative to the caller's tap environment.
def promote (lib : List Tree) (t : Tree) := t :: lib

theorem retained (lib : List Tree) (t : Tree) :
    (promote lib t).head? = some t := rfl

theorem closure (env : Nat → UInt8) (op : UInt8 → UInt8 → UInt8) (a b : Tree) :
    run env (.node op a b) = op (run env a) (run env b) := rfl

-- Replacing a repeated subtree by its previously computed value.
theorem abstraction (env : Nat → UInt8) (a : Tree) (k : UInt8 → UInt8 → UInt8) :
    run env (.node k a a) = (let localValue := run env a; k localValue localValue) := rfl

def reuse (frequency body call setup : Nat) :=
  min (frequency * body) (setup + frequency * call)

theorem priced (frequency body call setup : Nat) :
    reuse frequency body call setup ≤ frequency * body :=
  Nat.min_le_left _ _

def next (parent cold warm : Nat) := min parent (min cold warm)

theorem generation (p c w : Nat) :
    next p c w ≤ p ∧ next p c w ≤ c ∧ next p c w ≤ w ∧
    (next p c w = p ∨ next p c w = c ∨ next p c w = w) := by
  unfold next
  omega

theorem budget (cold warm : Nat) (hc : cold = 256) (hw : warm = 256) :
    cold = warm := hc.trans hw.symm

end Inherit

namespace Inherit

-- A named computation may occur on either side of any composed operation.
inductive Template where
  | ref
  | atom (t : Tree)
  | join (op : UInt8 → UInt8 → UInt8) (a b : Template)

def expand (body : Tree) : Template → Tree
  | .ref => body
  | .atom t => t
  | .join op l r => .node op (expand body l) (expand body r)

def cached (env : Nat → UInt8) (value : UInt8) : Template → UInt8
  | .ref => value
  | .atom t => run env t
  | .join op l r => op (cached env value l) (cached env value r)

theorem sharing (env : Nat → UInt8) (body : Tree) (program : Template) :
    run env (expand body program) = cached env (run env body) program := by
  induction program with
  | ref => rfl
  | atom t => rfl
  | join op l r hl hr => simp only [expand, run, cached, hl, hr]

def evolve (lib added : List Tree) (old fresh : Nat) :=
  if fresh < old then (added ++ lib).take 16 else lib

theorem noRegression (lib added : List Tree) (old fresh : Nat) (h : old ≤ fresh) :
    evolve lib added old fresh = lib := by
  simp [evolve, Nat.not_lt.mpr h]

theorem bounded (lib added : List Tree) (old fresh : Nat) (h : lib.length ≤ 16) :
    (evolve lib added old fresh).length ≤ 16 := by
  unfold evolve
  split
  · rw [List.length_take]
    omega
  · exact h

def portfolio (parent cold warm cold2 warm2 : Nat) :=
  next (next parent cold warm) cold2 warm2

theorem twoRounds (p c w x y : Nat) :
    portfolio p c w x y ≤ p ∧ portfolio p c w x y ≤ c ∧
    portfolio p c w x y ≤ w ∧ portfolio p c w x y ≤ x ∧
    portfolio p c w x y ≤ y := by
  unfold portfolio next
  omega

end Inherit

theorem measuredInheritance :
    Inherit.portfolio (676713+3199) (676666+3254) (676688+3240) (676475+3301) (676391+3289) = 679680 := by decide

import Orbits
namespace Warm

-- Each transition sees the same causal input, with independent residuals.
variable {S F X : Type}
def both (s : S → X → S) (f : F → X → F) (b : S × F) (x : X) :=
  (s b.1 x, f b.2 x)

theorem independent (s : S → X → S) (f : F → X → F)
    (b : S × F) (xs : List X) :
    xs.foldl (both s f) b = (xs.foldl s b.1, xs.foldl f b.2) := by
  induction xs generalizing b with
  | nil => rfl
  | cons x xs ih => exact ih _

def emit (file : Nat) (p : S → Nat) (q : F → Nat) (b : S × F) :=
  if file < 10 then p b.1 else q b.2

theorem splice (s : S → X → S) (f : F → X → F)
    (b : S × F) (xs : List X) (file : Nat) (p : S → Nat) (q : F → Nat) :
    emit file p q (xs.foldl (both s f) b) =
    if file < 10 then p (xs.foldl s b.1) else q (xs.foldl f b.2) := by
  rw [independent]
  rfl

def keys := ([0,2,1,-1] : List Int).flatMap fun a =>
  [true,false].flatMap fun c => [0,87].map fun k => (a,c,k)

import Inheritance
namespace Transitions

inductive Action where
  | keep | zero | half | restore | joint
  deriving DecidableEq

-- Live recurrent vector, preceding snapshot, live correction row.
def cross {V W : Type} (zero : V) (halve : V → V) (fade : W → W)
    (a : Action) (prev file : Nat) (s : V × V × W) : V × V × W :=
  if prev = file then s else
    let v := match a with
      | .keep => s.1
      | .zero => zero
      | .half | .joint => halve s.1
      | .restore => s.2.1
    (v, s.1, if a = .joint then fade s.2.2 else s.2.2)

variable {V W : Type} (z : V) (h : V → V) (f : W → W)
  (a : Action) (i j : Nat) (s : V × V × W)

theorem inside : cross z h f a i i s = s := by simp [cross]

theorem snapshot (ne : i ≠ j) :
    (cross z h f a i j s).2.1 = s.1 := by simp [cross,ne]

theorem restore (ne : i ≠ j) :
    cross z h f .restore i j s = (s.2.1,s.1,s.2.2) := by simp [cross,ne]

theorem selective (ha : a ≠ .joint) :
    (cross z h f a i j s).2.2 = s.2.2 := by
  by_cases e : i = j <;> simp [cross,e,ha]

theorem joint (ne : i ≠ j) :
    cross z h f .joint i j s = (h s.1,s.1,f s.2.2) := by simp [cross,ne]

inductive Plan where
  | single_keep | reset | half | restore | mixed
  deriving DecidableEq

def keys := [Plan.single_keep,.reset,.half,.restore,.mixed].flatMap fun p =>
  [true,false].flatMap fun c => [0,87].map fun k => (p,c,k)

end Transitions

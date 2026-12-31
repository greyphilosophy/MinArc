import Std

namespace Families

abbrev History := BitVec 5

def parity (x : History) : Bool :=
  (((x[0] ^^ x[1]) ^^ x[2]) ^^ x[3]) ^^ x[4]

def dot (x a : History) := parity (x &&& a)

def label (x a b c : History) := (dot x a, dot x b, dot x c)

theorem swap (x y a b c : History) :
    label x a b c = label y a b c ↔ label x b a c = label y b a c := by
  simp [label, and_left_comm]

theorem addRow (x y a b c : History) :
    label x a b c = label y a b c ↔
    label x (a ^^^ b) b c = label y (a ^^^ b) b c := by
  simp only [label, Prod.mk.injEq, dot, parity]
  bv_decide

-- Equality of the complete partition can be tested by its kernel.
theorem kernel (x y a b c : History) :
    label x a b c = label y a b c ↔
    label (x ^^^ y) a b c = (false,false,false) := by
  simp only [label, Prod.mk.injEq, dot, parity]
  bv_decide

theorem count : 31 * 30 * 28 = 155 * (7 * 6 * 4) := by decide

inductive Gate where | con | dis | cubic

def gate (g : Gate) (x : History) : Bool :=
  match g with
  | .con => x[3] && x[4]
  | .dis => x[3] || x[4]
  | .cubic => x[3] && x[4] && x[1]

def shear (g : Gate) (x : History) :=
  x ^^^ (if gate g x then 1 else 0)

theorem involution (g : Gate) (x : History) : shear g (shear g x) = x := by
  cases g <;> simp only [shear, gate] <;> bv_decide

def lift (a b : UInt8) :=
  let d := b - a
  (a + (d >>> 1), d)

def undo (p : UInt8 × UInt8) :=
  let a := p.1 - (p.2 >>> 1)
  (a, p.2 + a)

theorem lift_exact (a b : UInt8) : undo (lift a b) = (a,b) := by
  simp only [undo,lift,Prod.mk.injEq]
  bv_decide

def rank (p x : UInt8) := if x = p then 0 else if x = 0 then p else x

theorem rank_exact (p x : UInt8) : rank p (rank p x) = x := by
  unfold rank
  bv_decide

-- Replicate any causal predictor from the already reconstructed prefix.
def recode (predict : List UInt8 → UInt8) (decode : Bool)
    (past : List UInt8) : List UInt8 → List UInt8
  | [] => []
  | x :: xs =>
    let y := rank (predict past) x
    y :: recode predict decode ((if decode then y else x) :: past) xs

theorem causal (p : List UInt8 → UInt8) (xs past : List UInt8) :
    recode p true past (recode p false past xs) = xs := by
  induction xs generalizing past with
  | nil => rfl
  | cons x xs ih => simp [recode,rank_exact,ih]

-- A sorted-column certificate supplies the last symbol and predecessor
-- relation for each row visited, allowing periodic strings as well.
structure Column where
  last : Nat → UInt8
  lf : Nat → Nat

def walk (t : Column) (i : Nat) : Nat → List UInt8
  | 0 => []
  | n+1 => t.last i :: walk t (t.lf i) n

def valid (t : Column) (i : Nat) : List UInt8 → Prop
  | [] => True
  | x :: xs => t.last i = x ∧ valid t (t.lf i) xs

theorem traverse (t : Column) (i : Nat) (xs : List UInt8) (h : valid t i xs) :
    walk t i xs.length = xs := by
  induction xs generalizing i with
  | nil => rfl
  | cons x xs ih =>
    simp only [valid] at h
    simp only [List.length_cons, walk, h.1, ih _ h.2]

theorem primary (t : Column) (i : Nat) (xs : List UInt8)
    (h : valid t i xs.reverse) : (walk t i xs.length).reverse = xs := by
  simpa using congrArg List.reverse (traverse t i xs.reverse h)

-- For bijective sorting, visit the Lyndon cycles in ascending order
-- and prepend each reconstructed factor.
abbrev Factor := Nat × List UInt8

theorem cycles (t : Column) (fs : List Factor)
    (h : ∀ f ∈ fs, valid t f.1 f.2.reverse) :
    (fs.map fun f => (walk t f.1 f.2.length).reverse).reverse.flatten =
      (fs.map Prod.snd).reverse.flatten := by
  rw [List.map_congr_left (fun f hf => primary t f.1 f.2 (h f hf))]

end Families

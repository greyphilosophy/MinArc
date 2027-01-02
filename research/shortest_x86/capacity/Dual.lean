import Std

namespace MinArc.Dual

inductive Mode where
  | parallel | residual | specialized | competitive
  deriving DecidableEq

-- Ideal fixed-grid semantics. The implementation uses floating point
-- before quantization. The two expert scores exclude the shared prior.
abbrev Prob := Fin 65537
structure Scores where
  base : Int
  left : Int
  right : Int
  route : Bool
  gate : Prob

def mix (a b g : Prob) : Prob :=
  ⟨(a.val * (65536 - g.val) + b.val * g.val) / 65536, by
    have h := Nat.add_le_add
      (Nat.mul_le_mul_right (65536 - g.val) (show a.val ≤ 65536 by omega))
      (Nat.mul_le_mul_right g.val (show b.val ≤ 65536 by omega))
    rw [← Nat.mul_add, Nat.sub_add_cancel (show g.val ≤ 65536 by omega)] at h
    omega⟩

variable (squash : Int → Prob)

def predict (m : Mode) (s : Scores) : Prob :=
  let a := squash (s.base+s.left)
  let b := squash (s.base+s.right)
  match m with
  | .parallel => mix a b 32768
  | .residual => squash (s.base+s.left+s.right)
  | .specialized => if s.route then b else a
  | .competitive => mix a b s.gate

-- Signed training errors in units of 1/65536. None skips the update.
def errors (m : Mode) (s : Scores) (y : Bool) : Option Int × Option Int :=
  let err := fun p : Prob => some ((if y then 65536 else 0 : Int) - p.val)
  let a := err (squash (s.base+s.left))
  let b := err (squash (s.base+s.right))
  match m with
  | .residual => (a, err (predict squash m s))
  | .specialized => if s.route then (none,b) else (a,none)
  | _ => (a,b)

theorem parallelSymmetry (a b : Prob) : mix a b 32768 = mix b a 32768 := by
  apply Fin.ext
  change (a.val * 32768 + b.val * 32768) / 65536 =
         (b.val * 32768 + a.val * 32768) / 65536
  rw [Nat.add_comm]

theorem residualIdentity (s : Scores) (h : s.right = 0) :
    predict squash .residual s = squash (s.base+s.left) := by
  simp [predict,h]

theorem oneSpecialist (s : Scores) (y : Bool) :
    ((errors squash .specialized s y).1 = none ↔ s.route = true) ∧
    ((errors squash .specialized s y).2 = none ↔ s.route = false) := by
  cases h : s.route <;> simp [errors,h]

theorem neutralGate (s : Scores) (h : s.gate = 32768) :
    predict squash .competitive s = predict squash .parallel s := by
  simp [predict,h]

-- The gate learner moves toward the expert that would reduce error.
def gateDelta (s : Scores) (y : Bool) : Int :=
  let q := predict squash .competitive s
  ((if y then 65536 else 0 : Int) - q.val) *
    ((squash (s.base+s.right)).val - (squash (s.base+s.left)).val : Int)

theorem agreement (s : Scores) (y : Bool) (h : s.left = s.right) :
    gateDelta squash s y = 0 := by simp [gateDelta,h]

end MinArc.Dual

namespace MinArc.Dual

-- Externally measured GCC 14.2 prices, each row contains the arithmetic
-- stream and non-stream bytes for default, no-tree-ter and no-inline.
def prices : List (Nat × List Nat) :=
  [(244573,[1536,1520,1616]), (244319,[1808,1760,1840]),
   (244774,[1920,1856,1840]), (244526,[1776,1776,1888]),
   (244316,[1984,1920,1936]), (244286,[1792,1728,1872]),
   (244665,[1792,1728,1856]), (244767,[1792,1728,1856]),
   (244197,[1808,1744,1872]), (244199,[1808,1744,1872])]

def totals := prices.flatMap fun (s,rs) => rs.map (s + ·)

theorem book1 :
    totals.length = 30 ∧ 245941 ∈ totals ∧
    totals.all (fun n => 245941 ≤ n) = true ∧
    244286 + 1728 = 245941 + 73 ∧
    244199 + 1744 = 245941 + 2 ∧
    244767 + 1728 = 245941 + 554 := by decide

end MinArc.Dual

import Std

namespace Weighted

-- A term is a chain of scale-and-residual operations, inside out.
abbrev Step := Nat × Nat
def eval (x : Nat) : List Step → Nat
  | [] => x
  | (k,r)::p => k * eval x p + r

def coeff : List Step → Step
  | [] => (1,0)
  | (k,r)::p => (k * (coeff p).1, k * (coeff p).2 + r)

theorem expansion (x : Nat) (p : List Step) :
    eval x p = (coeff p).1 * x + (coeff p).2 := by
  induction p with
  | nil => simp [eval, coeff]
  | cons a p ih =>
    rcases a with ⟨k,r⟩
    simp [eval, coeff, ih, Nat.mul_add, Nat.mul_assoc, Nat.add_assoc]

def stepCost (s : Step) := if s.1 = 1 ∨ s.2 = 0 then 3 else 4
def cost (p : List Step) := (p.map stepCost).sum
theorem overhead (s : Step) (p : List Step) : 3 ≤ cost (s::p) := by
  simp [cost, stepCost]
  split <;> omega

-- Dominance for equal maps, with the same feasible token schedule.
theorem prune (a b digits : Nat) (h : a ≤ b) :
    19 + a + digits ≤ 19 + b + digits := by omega

def extend (fuel : Nat) : List Nat :=
  match fuel with
  | 0 => [1]
  | n+1 => (extend n).flatMap fun k => [k,3*k,5*k,9*k]

theorem fuelBound (n : Nat) : (extend n).length = 4^n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have aux (l : List Nat) : (l.map (fun _ => 4 : Nat → Nat)).sum = l.length * 4 := by
      induction l with
      | nil => rfl
      | cons a l h => simp only [List.map_cons, List.sum_cons, List.length_cons, h]; omega
    simp only [extend, List.length_flatMap, Function.comp_def, List.length_cons, List.length_nil]
    rw [aux, ih, Nat.pow_succ]

def digits : List Nat := [0, 255, 255, 0, 255, 199, 199, 231, 0, 192, 120, 255, 224, 192, 199, 192, 255, 255, 0, 128, 128, 252, 199, 128, 128, 255, 0, 128, 252, 224, 224, 0, 224, 224, 248, 192, 248, 216, 0, 0, 0, 255, 128, 199, 224, 199, 254, 0, 0, 255, 255, 56, 128, 240, 254, 231, 0, 128, 192, 199, 248, 3, 254, 199, 1, 15, 192, 255, 255, 0, 0, 255, 0, 0, 0, 255]

-- Validate both inverse directions over the complete byte domain.
def domain := List.range 256
def inverse (k : Nat) :=
  match k with
  | 1 => 1
  | 3 => 171
  | 5 => 205
  | 9 => 57
  | 15 => 239
  | 25 => 41
  | 27 => 19
  | 45 => 165
  | 81 => 177
  | _ => 0
def rank (k r x : Nat) := ((x+256-r)*inverse k)%256
def allowed (signed : Bool) (z : Nat) : Bool :=
  if signed then (0 < z && z < 64) || z ≥ 192 else 0 < z && z < 128

def misses (k r : Nat) (signed : Bool) :=
  (digits.filter fun x => !(allowed signed (rank k r x))).length

def scales := (extend 2).eraseDups
theorem inverseOK : (scales.all fun k => domain.all fun x =>
    (x*k*inverse k)%256 == x && (x*inverse k*k)%256 == x) = true := by
  native_decide

-- A direct digit is one byte. Escape adds one. Relax all nonempty
-- programs to three bytes and allow even layouts with wide cursors.
def lower (k r : Nat) (signed : Bool) :=
  571228 + 19 + (if k = 1 ∧ r = 0 then 0 else 3) +
    digits.length + misses k r signed

theorem minimum :
    (scales.all fun k => domain.all fun r => [true,false].all fun s =>
      571335 ≤ lower k r s) = true ∧
    lower 1 185 false = 571335 ∧
    cost [(1,185)] = 3 ∧
    (digits.all fun x => (rank 1 185 x + 185)%256 == x) = true := by
  native_decide

def defect (p : List Step) (extra : Nat) := cost p + extra

theorem budget (p : List Step) (extra incumbent : Nat)
    (h : incumbent ≤ 571323 + cost p) :
    incumbent ≤ 571323 + defect p extra := by
  unfold defect
  omega

-- Invert a residual step by modular multiplication. Every byte is
-- admissible as an escape, direct ranks must lie in the smaller set.
theorem residualRoundTrip :
    (scales.all fun k => domain.all fun r => domain.all fun x =>
      (k * rank k r x + r) % 256 == x) = true := by
  native_decide

def readRank (s : Bool) (token : Nat) :=
  if s && token ≥ 128 then token / 2 + 128 else token / 2

theorem directRoundTrip :
    ([true,false].all fun s => domain.all fun z => [0,1].all fun e =>
      !(allowed s z) ||
      (readRank s ((2*z+e)%256) == z && (2*z+e)%256%2 == e)) = true := by
  native_decide

end Weighted

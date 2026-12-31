import Std
namespace Curvature

/- Integer identities for a scaled, linearized online update. The input
   logit sensitivities and local slopes are observations, not derivatives
   through integer arithmetic coding or a theorem about floating point. -/
structure Sample where
  variance : Nat
  left : Int
  right : Int

def gram (xs : List Sample) (u v : Int) : Int :=
  (xs.map fun s => (s.variance : Int) * (s.left*u+s.right*v) *
    (s.left*u+s.right*v)).sum

theorem square_nonnegative (a : Int) : 0 ≤ a*a := by
  by_cases h : 0 ≤ a
  · exact Int.mul_nonneg h h
  · have hn : a ≤ 0 := by omega
    exact Int.mul_nonneg_of_nonpos_of_nonpos hn hn

theorem curvature_nonnegative (xs : List Sample) (u v : Int) :
    0 ≤ gram xs u v := by
  induction xs with
  | nil => simp [gram]
  | cons s xs ih =>
    simp only [gram, List.map_cons, List.sum_cons] at ih ⊢
    rw [Int.mul_assoc]
    exact Int.add_nonneg (Int.mul_nonneg (Int.ofNat_nonneg _) (square_nonnegative _)) ih

theorem interaction (a b : Int) :
    (a+b)*(a+b) = a*a + b*b + (a*b + a*b) := by
  simp only [Int.add_mul, Int.mul_add, Int.mul_comm, Int.mul_left_comm, Int.mul_assoc]
  omega

-- A normal-equation solution minimizes a quadratic if the remainder is PSD.
theorem stationary_minimum {V : Type} (loss : V → Int) (atPoint : V)
    (linear remainder : V → Int)
    (expansion : ∀ z, loss z = loss atPoint + linear z + remainder z)
    (stationary : ∀ z, linear z = 0)
    (psd : ∀ z, 0 ≤ remainder z) (z : V) : loss atPoint ≤ loss z := by
  have a := expansion z
  have b := stationary z
  have c := psd z
  omega

-- Recenter at the new rates. Implied bits have no direct loss but retain
-- the state derivative for the next step.
def advance (dw x eta dp residual rate direction : Int) :=
  dw + x*eta*(direction*residual-rate*dp)

theorem refreshed (dw x eta dp residual rate direction delta : Int) :
    advance dw x eta dp residual (rate+delta) direction =
    advance dw x eta dp residual rate direction - x*eta*delta*dp := by
  simp only [advance, Int.add_mul, Int.mul_sub, Int.mul_add, Int.mul_assoc]
  omega

def tick (skipped : Bool) (g direct state : Int) :=
  (if skipped then g else g+direct, state)

theorem implied (g direct dw x eta dp residual rate direction : Int) :
    tick true g direct (advance dw x eta dp residual rate direction) =
    (g, advance dw x eta dp residual rate direction) := rfl

structure Rates where
  low : Nat
  high : Nat
  lowMiss : Nat
  highMiss : Nat

def select (r : Rates) (history : Nat) (group : Bool) :=
  if history % 2 = 1 then (if group then r.highMiss else r.lowMiss)
  else (if group then r.high else r.low)

theorem causal (r : Rates) (h₁ h₂ : Nat) (b : Bool)
    (same : h₁ % 2 = h₂ % 2) : select r h₁ b = select r h₂ b := by
  simp [select, same]

structure Row where
  name : String
  main : Nat
  packed : Nat
  deriving DecidableEq, Repr

def total (r : Row) := 998 + 104 + 37781 + 4628 + 18275 + r.main + r.packed

def Minimum (rs : List Row) (w : Row) := w ∈ rs ∧ ∀ r ∈ rs, total w ≤ total r

theorem safe {rs : List Row} {w old : Row} (h : Minimum rs w) (keep : old ∈ rs) :
    total w ≤ total old := h.2 old keep

theorem checked {rs : List Row} {w : Row}
    (ok : (decide (w ∈ rs) && rs.all (fun r => decide (total w ≤ total r))) = true) :
    Minimum rs w := by simpa [Minimum, List.all_eq_true] using ok
end Curvature

namespace Curvature
-- The projected two-rate system at the transferred matrix. Coefficients
-- are in millibits, with integer steps of 1/32 from (24,64)/32.
def objective (i j : Int) : Int :=
  64*(1230288*i - 490732*j) + 10028008*i*i + 1730264*i*j + 1396245*j*j

theorem residual (x y : Int) :
    objective (x-5) (y+14) - objective (-5) 14 =
    216283*((4*x+y)*(4*x+y)) + 6567480*(x*x) + 1179962*(y*y) +
    2682048*x - 963308*y := by
  simp only [objective, Int.add_mul, Int.mul_add, Int.sub_mul, Int.mul_sub,
    Int.mul_assoc, Int.mul_comm, Int.mul_left_comm, Int.one_mul, Int.mul_one]
  simp only [← Int.mul_assoc]
  omega

theorem square_bound (x : Int) : x ≤ x*x ∧ -x ≤ x*x := by
  by_cases h : 1 ≤ x
  · have m := Int.mul_le_mul_of_nonneg_left h (show 0 ≤ x by omega)
    rw [Int.mul_one] at m
    omega
  by_cases h' : x ≤ -1
  · have m := Int.mul_le_mul_of_nonneg_left (show 1 ≤ -x by omega)
      (show 0 ≤ -x by omega)
    rw [Int.mul_one, Int.neg_mul_neg] at m
    omega
  have : x = 0 := by omega
  simp [this]

theorem joint_optimal (i j : Int) : objective (-5) 14 ≤ objective i j := by
  have h := residual (i+5) (j-14)
  rw [show i+5-5 = i by omega, show j-14+14 = j by omega] at h
  have a := square_nonnegative (4*(i+5)+(j-14))
  have b := square_bound (i+5)
  have c := square_bound (j-14)
  omega
end Curvature

import Std
/-!
Reverse mode for the active entries of a shared-probability linear mixer.
The gradient supplied for the current loss is the one with respect to the
score z, including the forecast nonlinearity. The scalar slope supplied is
df/dz. These integer identities verify the linearized algebra given those
inputs. They make no claim about differentiation through quantization or
the error of a binary floating-point implementation.
-/
namespace Mixer

-- x is a fixed feature, a is the incoming adjoint on the updated weight,
-- dw perturbs the weight and dr perturbs a multiplier at a nominal value
-- of 1. All coordinates share one base rate, prediction and bit.
structure Active where
  x : Int
  a : Int
  dw : Int
  dr : Int

def dz (xs : List Active) := (xs.map fun v => v.x * v.dw).sum
def back (xs : List Active) := (xs.map fun v => v.a * v.x).sum
def grad (y f rate : Int) (v : Active) := v.a * v.x * (y-f) * rate

-- Rate update w' = w + r * multiplier * (y-f) * x. We pair an arbitrary
-- perturbation df with a chosen score adjoint u.
def moved (y f rate df : Int) (xs : List Active) :=
  (xs.map (fun v => v.a*(v.dw + rate*v.dr*(y-f)*v.x - rate*df*v.x))).sum

def pulled (y f rate u : Int) (xs : List Active) :=
  (xs.map (fun v => (v.a+v.x*u)*v.dw + grad y f rate v * v.dr)).sum

private theorem coordinate (y f rate df u : Int) (v : Active) :
    v.a*(v.dw + rate*v.dr*(y-f)*v.x - rate*df*v.x)
      + rate*df*(v.a*v.x) + u*(v.x*v.dw)
    = (v.a+v.x*u)*v.dw + grad y f rate v * v.dr := by
  simp only [grad, Int.mul_sub, Int.sub_mul, Int.mul_add, Int.add_mul, Int.mul_assoc,
    Int.mul_comm, Int.mul_left_comm]
  omega

theorem pair (y f rate df u : Int) (xs : List Active) :
    moved y f rate df xs + rate*df*back xs + u*dz xs = pulled y f rate u xs := by
  induction xs with
  | nil => simp [moved, back, dz, pulled]
  | cons v vs ih =>
    have one := coordinate y f rate df u v
    simp only [moved, back, dz, pulled, List.map_cons, List.sum_cons] at ih ⊢
    rw [Int.mul_add (rate*df) (v.a*v.x), Int.mul_add u (v.x*v.dw)]
    omega

-- Incoming direct loss gradient b on the score and derivative slope df/dz.
-- The scalar feedback term includes *all* active entries.
def scoreAdjoint (b slope rate : Int) (xs : List Active) :=
  b - slope * rate * back xs

theorem matrix_adjoint (y f rate slope b : Int) (xs : List Active) :
    moved y f rate (slope*dz xs) xs + b * dz xs =
    pulled y f rate (scoreAdjoint b slope rate xs) xs := by
  rw [← pair y f rate (slope*dz xs)]
  unfold scoreAdjoint
  simp only [Int.sub_mul, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
  omega

-- Per-row and per-feature gradients are obtained by tying all multipliers
-- in that group to one perturbation and summing the entry gradients.
theorem tied (y f rate d : Int) (xs : List Active) :
    (xs.map (fun v => grad y f rate v * d)).sum =
    (xs.map (grad y f rate)).sum * d := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons, ih, Int.add_mul]

end Mixer

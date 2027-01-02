import Std

namespace MinArc.QuadraticRate

-- 1. Twice the interpolant on the normalized interval [-1,1].
def q (a b c x : Int) := a*(x*x) + b*x + c

theorem reconstruct (l m r : Int) :
    let f := q (l+r-2*m) (r-l) (2*m)
    f (-1) = 2*l ∧ f 0 = 2*m ∧ f 1 = 2*r := by
  simp [q]
  omega

theorem unique (a b c l m r : Int)
    (hl : q a b c (-1) = 2*l) (hm : q a b c 0 = 2*m)
    (hr : q a b c 1 = 2*r) :
    a = l+r-2*m ∧ b = r-l ∧ c = 2*m := by
  simp [q] at *
  omega

-- 2. Clear denominators by measuring x in units of 1/d and scaling
-- the linear and constant terms by d and d^2 respectively.
def deriv (a b x : Int) := a*x+a*x+b

theorem tangent (a b c x y : Int) :
    q a b c y - q a b c x =
      a*((y-x)*(y-x)) + deriv a b x*(y-x) := by
  simp only [q,deriv,Int.mul_sub,Int.sub_mul,Int.add_mul,Int.mul_add,
    Int.mul_assoc,Int.mul_comm,Int.mul_left_comm]
  omega

theorem square (x : Int) : 0 ≤ x*x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)

theorem convex (a b c x y : Int) (ha : 0 ≤ a) :
    deriv a b x*(y-x) ≤ q a b c y - q a b c x := by
  rw [tangent]
  have := Int.mul_nonneg ha (square (y-x))
  omega

-- 3. The vertex -b/(2a) is exact on the denominator 2a grid.
def clip (d x : Int) := max (-d) (min d x)

theorem vertex (a b c y : Int) (ha : 0 < a)
    (hy : -(a+a) ≤ y ∧ y ≤ a+a) :
    let x := clip (a+a) (-b);
    -(a+a) ≤ x ∧ x ≤ a+a ∧
      q a (b*(a+a)) c x ≤ q a (b*(a+a)) c y := by
  let x := clip (a+a) (-b)
  have edge : 0 ≤ (x+b)*(y-x) := by
    by_cases l : -b < -(a+a)
    · apply Int.mul_nonneg <;> unfold x clip <;> omega
    by_cases r : a+a < -b
    · apply Int.mul_nonneg_of_nonpos_of_nonpos <;> unfold x clip <;> omega
    have h : x+b=0 := by unfold x clip; omega
    rw [h,Int.zero_mul]
    omega
  have eq : deriv a (b*(a+a)) x*(y-x) = (a+a)*((x+b)*(y-x)) := by
    simp only [deriv,Int.mul_add,Int.add_mul,Int.mul_assoc,Int.mul_comm,Int.mul_left_comm] <;> omega
  have h := convex a (b*(a+a)) c x y (by omega)
  rw [eq] at h
  have hn := Int.mul_nonneg (show 0 ≤ a+a by omega) edge
  change -(a+a) ≤ x ∧ x ≤ a+a ∧ q a (b*(a+a)) c x ≤ q a (b*(a+a)) c y
  exact ⟨by unfold x clip; omega, by unfold x clip; omega, by omega⟩

theorem endpoint (a b c d x : Int) (ha : a ≤ 0) (hx : -d ≤ x ∧ x ≤ d) :
    q a b c (if b < 0 then d else -d) ≤ q a b c x := by
  have h := Int.mul_nonneg (show 0 ≤ d-x by omega) (show 0 ≤ d+x by omega)
  simp only [Int.sub_mul,Int.mul_add,Int.mul_comm x d] at h
  have hq := Int.mul_le_mul_of_nonneg_left (show x*x ≤ d*d by omega) (show 0 ≤ -a by omega)
  simp only [Int.neg_mul] at hq
  unfold q
  split
  · have := Int.mul_nonneg_of_nonpos_of_nonpos (show b ≤ 0 by omega) (show x-d ≤ 0 by omega)
    rw [Int.mul_sub] at this
    omega
  · have := Int.mul_le_mul_of_nonneg_left hx.1 (show 0 ≤ b by omega)
    simp only [Int.neg_mul_neg]
    omega

-- 4. Five equally spaced samples. The errors at the three interpolation
-- nodes vanish. A quadratic has zero third differences, so the remaining
-- two errors satisfy these bounds if the sampled loss has |Δ³| ≤ m.
theorem midpointError (u v m : Int)
    (left : -m ≤ 3*u+v ∧ 3*u+v ≤ m)
    (right : -m ≤ u+3*v ∧ u+3*v ≤ m) :
    -m ≤ 2*u ∧ 2*u ≤ m ∧ -m ≤ 2*v ∧ 2*v ≤ m := by omega

-- 5. Conditional trust interval tests for the same objective.
theorem contract (best outer err : Int) (h : best+2*err ≤ outer)
    (inside outside : Int) (hi : inside ≤ best+err) (ho : outer-err ≤ outside) :
    inside ≤ outside := by omega

theorem expand (best probe err : Int) (h : probe+2*err < best)
    (inside outside : Int) (hi : best-err ≤ inside) (ho : outside ≤ probe+err) :
    outside < inside := by omega

-- 6. Residual sums give squared mean loss up to the fixed vote count squared.
theorem collective (own others step : Int) :
    (own+others+step)*(own+others+step)-(own+others)*(own+others) =
      (own+step)*(own+step)-own*own + 2*(others*step) := by
  simp only [Int.add_mul,Int.mul_add,Int.mul_comm step others]
  omega

-- 7. A conservative stream forecast must pay for the full reader.
theorem profitable (oldReader oldStream reader forecast error actual : Nat)
    (bound : actual ≤ forecast+error)
    (budget : reader+forecast+error < oldReader+oldStream) :
    reader+actual < oldReader+oldStream := by omega

def plans : List (List Nat) := [4,5].flatMap fun mode =>
  [1,2].map fun radius => [mode,256,radius,47]

end MinArc.QuadraticRate

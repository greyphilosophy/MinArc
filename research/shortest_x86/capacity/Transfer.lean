import Std

namespace MinArc.Transfer

-- Exact two-coordinate projection error, clearing the squared norm.
-- x,y are activations, u,v weights, and a,b a direction.
theorem lostScore (x y u v a b : Int) :
    (a*a+b*b)*(x*u+y*v) - (a*x+b*y)*(a*u+b*v) =
    (b*x-a*y)*(b*u-a*v) := by
  simp only [Int.sub_eq_add_neg, Int.mul_add, Int.add_mul, Int.neg_mul,
    Int.mul_neg, Int.neg_neg, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
  omega

theorem exactMerge (x y u v : Int) (h : x = y) :
    (x+y)*(u+v) = 2*(x*u+y*v) := by
  subst y
  simp only [Int.mul_add, Int.add_mul]
  omega

theorem studentError (teacher student target : Int) :
    target-student = (target-teacher)+(teacher-student) := by omega

theorem grouping (w i : Nat) (h : 4 ≤ w) : i % (w/4) < w/4 :=
  Nat.mod_lt _ (by omega)

end MinArc.Transfer

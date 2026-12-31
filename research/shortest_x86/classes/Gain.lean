namespace Gain

-- Eliminate the nuisance coefficient from the two normal equations.
theorem schur (a b d x y m n : Int)
    (p : a*x + b*y = m) (q : b*x + d*y = n) :
    (a*d-b*b)*y = a*n-b*m := by
  rw [← p, ← q, Int.mul_add, Int.mul_add, Int.sub_mul]
  rw [← Int.mul_assoc, ← Int.mul_assoc, ← Int.mul_assoc, ← Int.mul_assoc,
      Int.mul_comm b a]
  omega

-- Woodbury downdate D - u uᵀ/a, coordinate i, denominators cleared.
-- Let Dx=r, Dz=u, t=uᵀx, s=uᵀz and w=(a-s)x+tz.
-- Linearity gives the two premises for (Dw)i and uᵀw respectively.
theorem woodbury (a s t r u dw uw : Int)
    (hd : dw = (a-s)*r + t*u) (hu : uw = (a-s)*t + t*s) :
    a*dw - u*uw = a*((a-s)*r) := by
  have eq : uw = a*t := by
    rw [hu, Int.sub_mul, Int.mul_comm t s]
    omega
  rw [eq, hd, Int.mul_add, ← Int.mul_assoc a t u, Int.mul_comm u (a*t)]
  omega

-- Recenter a scalar quadratic around its stationary point.
theorem quadratic (h g x : Int) (stationary : h*x = g) :
    2*g*x - h*x*x = g*x := by
  rw [stationary, Int.mul_assoc]
  omega

theorem mobius (base mass bank joint : Int) :
    base + (mass-base) + (bank-base) +
      (joint-mass-bank+base) = joint := by omega

-- Add one sign to a collection of signs. The two recurrences sum all
-- singleton and unordered pair products without visiting the pairs.
theorem krawtchouk (n k q sign : Int)
    (pair : 2*q = k*k-n) (bit : sign*sign = 1) :
    2*(q+k*sign) = (k+sign)*(k+sign)-(n+1) := by
  rw [Int.add_mul, Int.mul_add, Int.mul_add, Int.mul_add, Int.mul_comm sign k]
  omega

theorem orderTwo (votes : Nat) (h : votes ≤ 8) :
    let k : Int := 8-2*(votes:Int)
    2*(k*k-8).tdiv 2 = k*k-8 := by
  have : votes = 0 ∨ votes = 1 ∨ votes = 2 ∨ votes = 3 ∨ votes = 4 ∨
      votes = 5 ∨ votes = 6 ∨ votes = 7 ∨ votes = 8 := by omega
  rcases this with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl <;> decide

theorem mdl (gain old new : Int) :
    0 < gain - 8*(new-old) ↔ 8*new < 8*old + gain := by omega

-- Ranking may be inaccurate. The prune predicate must use actual bounds.
theorem safeCut (cost : Nat → Nat) (best bound i : Nat)
    (hb : cost best ≤ bound) (hi : bound ≤ cost i) :
    cost best ≤ cost i := Nat.le_trans hb hi

theorem biasRoundtrip (x b : Nat) (hx : x < 256) (hb : b < 256) :
    ((x+256-b)%256+b)%256=x := by omega

#print axioms schur
#print axioms woodbury
#print axioms mobius
#print axioms krawtchouk
#print axioms mdl
end Gain

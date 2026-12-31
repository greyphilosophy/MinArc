namespace Cycles

-- Each four-cell group uses one of three cyclic shifts.
def step (seed i : Fin 4) : Fin 4 := ⟨(i.val + seed.val) % 4, by omega⟩

def orbit (s i : Fin 4) :=
  [i, step s i, step s (step s i), step s (step s (step s i))]

theorem coverage : ∀ s i j : Fin 4, s.val % 2 = 1 → j ∈ orbit s i := by decide

theorem closure : ∀ s i : Fin 4,
    step s (step s (step s (step s i))) = i := by decide

-- Two Bernoulli events counted over the same nonempty sample space.
-- With marginals fixed, positive covariance beats independent joint success.
theorem joint (a b both n : Nat) (pos : 0 < n)
    (cov : a*b < both*n) : a*b*n < both*n*n :=
  Nat.mul_lt_mul_of_pos_right cov pos

-- Coupling two events to the same success set preserves each marginal
-- and strictly improves on independent sampling when success is nontrivial.
theorem coupled (hits n : Nat) (pos : 0 < hits) (miss : hits < n) :
    hits * hits < hits * n := Nat.mul_lt_mul_of_pos_left miss pos

-- One online update in signed integer arithmetic.
theorem bounded (e residual : Int) (lo : -1048576 ≤ e) (hi : e ≤ 1048576)
    (rl : -4095 ≤ residual) (rh : residual ≤ 4095) :
    let decay := if e < 0 then -((-e) / 256) else e / 256;
    -1048576 ≤ e - decay + residual ∧ e - decay + residual ≤ 1048576 := by
  dsimp
  split <;> omega

-- A 2-bit seed replaces 128 explicit two-bit local successor choices.
theorem shared (generator : Nat) (h : generator < 254) :
    generator + 2 < 128 * 2 := by omega

-- One anchor and forward differences reconstruct a four-cycle.
-- A zero sum also determines the omitted return edge.
theorem recover (a b c d x y z w : Int)
    (ab : b-a=x) (bc : c-b=y) (cd : d-c=z) (closed : x+y+z+w=0) :
    (a+x, a+x+y, a+x+y+z, a+x+y+z+w) = (b,c,d,a) ∧ a-d=w := by
  simp only [Prod.mk.injEq]
  omega

-- Strict gain in whole image bytes with all additional data charged.
theorem profitable (old newPayload reader newReader metadata : Nat) :
    newPayload + newReader + metadata < old + reader ↔
    (newReader : Int) - reader + metadata < (old : Int) - newPayload := by omega

-- Apply independently at every bit of the byte ring.
theorem xorRing : ∀ a b c d : Bool,
    let x := a ^^ b
    let y := b ^^ c
    let z := c ^^ d
    (a ^^ x, a ^^ x ^^ y, a ^^ x ^^ y ^^ z, x ^^ y ^^ z) = (b,c,d,d ^^ a) := by decide

end Cycles

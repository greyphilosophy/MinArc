import Init

namespace Benford

-- Integer CDF differences, including a rounded logarithmic CDF.
def mass (f : Nat → Nat) (a b : Nat) := f b - f a

theorem split (f : Nat → Nat) (a m b : Nat)
    (h : f a ≤ f m) (k : f m ≤ f b) :
    mass f a m + mass f m b = mass f a b := by
  unfold mass
  omega

def cells (f : Nat → Nat) (a : Nat) : Nat → Nat
  | 0 => 0
  | n+1 => cells f a n + mass f (a+n) (a+n+1)

theorem normalize (f : Nat → Nat) (mono : ∀ i j, i ≤ j → f i ≤ f j)
    (a n : Nat) : cells f a n = mass f a (a+n) := by
  induction n with
  | zero => simp [cells, mass]
  | succ n ih =>
    rw [cells, ih]
    exact split f a (a+n) (a+n+1) (mono _ _ (by omega)) (mono _ _ (by omega))

-- Exact common scale cancels before rounding, by cross multiplication.
theorem invariant (num den scale : Nat) :
    (scale * num) * den = num * (scale * den) := by
  rw [Nat.mul_assoc, Nat.mul_left_comm]

-- Likelihood form of ideal equal-weight regret. Divide sum by the
-- number of models for the mixture, hence at most log2(count) bits.
theorem mixture (xs : List Nat) (p : Nat) (h : p ∈ xs) : p ≤ xs.sum := by
  induction xs with
  | nil => simp at h
  | cons a xs ih =>
    simp only [List.mem_cons] at h
    rw [List.sum_cons]
    rcases h with rfl | tail
    · omega
    · have := ih tail
      omega

theorem blend (p q : Nat) (hp : 1 ≤ p) (up : p ≤ 4095) (hq : q ≤ 4096) :
    1 ≤ (63*p+q+32)/64 ∧ (63*p+q+32)/64 ≤ 4095 := by omega

def price (packet overhead : Nat) := packet + overhead

theorem minimum (a b c : Nat) :
    let w := min a (min b c)
    w ∈ [a,b,c] ∧ ∀ x ∈ [a,b,c], w ≤ x := by
  simp only [List.mem_cons, List.not_mem_nil, or_false]
  constructor
  · omega
  · intro x hx
    omega
end Benford

namespace Benford

-- Products of rational conditional masses at a common denominator.
-- The mixture numerator is the sum of the path numerators.
theorem regret (paths : List Nat) (p bits : Nat)
    (h : p ∈ paths) (budget : paths.length ≤ 2^bits) :
    p * paths.length ≤ paths.sum * 2^bits :=
  Nat.mul_le_mul (mixture paths p h) budget

-- Distribute a parent's mass in proportion to its children's
-- observations plus a prior of strength alpha.
theorem posterior (l r a b alpha : Nat) :
    (l + alpha*a) + (r + alpha*b) = (l+r) + alpha*(a+b) := by
  rw [Nat.mul_add]
  omega

-- The sum of child masses is preserved when
-- the next mask bit reverses their order.
theorem swap (a b : Nat) (flip : Bool) :
    (if flip then b else a) + (if flip then a else b) = a+b := by
  cases flip <;> simp [Nat.add_comm]
end Benford

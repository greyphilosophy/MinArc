import Std

namespace FiveExperts

-- The joint lexical input and retrieval query use the concatenated state.
def coord (head lane : Nat) := 16 * head + lane
theorem partition (i : Nat) (h : i < 64) :
    i/16 < 4 ∧ i%16 < 16 ∧ coord (i/16) (i%16) = i := by
  unfold coord
  omega

theorem unique (a b i j : Nat) (hi : i < 16) (hj : j < 16)
    (eq : coord a i = coord b j) : a = b ∧ i = j := by
  unfold coord at eq
  omega

-- Bounds on an exact scaled logit sum, before dividing by four.
theorem pooled (z : Fin 4 → Int) (lo hi : Int)
    (h : ∀ i, lo ≤ z i ∧ z i ≤ hi) :
    4*lo ≤ z 0 + z 1 + z 2 + z 3 ∧ z 0 + z 1 + z 2 + z 3 ≤ 4*hi := by
  have a := h 0
  have b := h 1
  have c := h 2
  have d := h 3
  omega

def depth (t : Nat) := if t < 4096 then 2 else if t < 65536 then 4 else 8
theorem live (t lag : Nat) (h : lag < min (depth t) t) :
    lag < 8 ∧ 0 < t-lag ∧ (t-1-lag)%8 < 8 := by
  unfold depth at h
  split at h <;> first | omega | (split at h <;> omega)

theorem ringDistinct (t i j : Nat) (a : i < min (depth t) t)
    (b : j < min (depth t) t) (ne : i ≠ j) :
    (t-1-i)%8 ≠ (t-1-j)%8 := by
  have u := live t i a
  have v := live t j b
  omega

-- For squash(x)=x/(1+|x|), the derivative is (1-|state|)^2.
-- Exact scaled magnitude after one recurrence step with carry 3/4.
theorem contraction (g s scale : Nat) :
    3*g*(scale-s)^2 ≤ 3*g*scale^2 :=
  Nat.mul_le_mul_left _ (Nat.pow_le_pow_left (Nat.sub_le _ _) _)

-- A quarter-state seed gains a quarter squared norm on an identical
-- context. int coordinates below represent exact fixed-point numerators.
def dot (xs : List Int) := (xs.map fun x => x*x).sum
theorem aligned (xs : List Int) : 0 ≤ dot xs := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons x xs ih =>
    have h : 0 ≤ x*x := by
      by_cases p : 0 ≤ x
      · exact Int.mul_nonneg p p
      · have a : 0 ≤ -x := by omega
        simpa only [Int.neg_mul_neg] using Int.mul_nonneg a a
    exact Int.add_nonneg h ih

-- Represent a seeded coordinate by a numerator with denominator four.
-- The dot-product numerator is the sum of squares. For a nonzero
-- context the seed out-scores a zero row before bias and later updates.
def seed (x : Int) : Int × Nat := (x, 4)
def seedScore (xs : List Int) := (xs.map fun x => (seed x).1*x).sum
theorem seedGain (xs : List Int) (x : Int) (hx : x ≠ 0) :
    0 < seedScore (x::xs) := by
  change 0 < x*x + dot xs
  have a := aligned xs
  have b : 0 < x*x := by
    by_cases p : 0 < x
    · exact Int.mul_pos p p
    · have n : 0 < -x := by omega
      simpa only [Int.neg_mul_neg] using Int.mul_pos n n
  omega

-- Absolute sum of products of normalized signed query coordinates.
theorem recallLimit (xs : List (Nat × Nat)) (n : xs.length ≤ 64)
    (h : ∀ x ∈ xs, x.1 ≤ 127 ∧ x.2 ≤ 127) :
    (xs.map fun x => x.1*x.2).sum ≤ 1032256 := by
  have aux : ∀ ys : List (Nat × Nat), (∀ x ∈ ys, x.1 ≤ 127 ∧ x.2 ≤ 127) →
      (ys.map fun x => x.1*x.2).sum ≤ ys.length * 16129 := by
    intro ys
    induction ys with
    | nil => simp
    | cons y ys ih =>
      intro k
      have u := k y (by simp)
      have v := Nat.mul_le_mul u.1 u.2
      have w := ih (fun x hx => k x (by simp [hx]))
      simp only [List.map_cons,List.sum_cons,List.length_cons]
      omega
  have z := aux xs h
  omega

-- Moment v'=(63*v+g²)/64. Values are scaled by 16, so the clipped
-- squared gradient and the moment are bounded by one scale unit.
theorem moment (v g2 scale : Nat) (a : v ≤ scale) (b : g2 ≤ scale) :
    63*v+g2 ≤ 64*scale ∧ 0 < 63*v+g2+1 := by omega

-- Gradient units here are quarters. Saturate at ±1 unit before
-- feeding the squared gradient to the second moment.
def clip (g : Int) := max (-1) (min 1 g)
theorem clipped (g : Int) : -1 ≤ clip g ∧ clip g ≤ 1 := by
  unfold clip
  omega

-- Exact decision on the buckets surviving the reciprocal-power cutoff.
theorem recallSupport (best score : Nat) (le : score ≤ best) :
    (best-score)/256 < 31 ↔ best < score + 7936 := by omega

def price (main packed : Nat) := main + packed + 61369
theorem improve (m p : Nat) :
    price m p < 569278 ↔ (493456 : Int) - m > (p : Int) - 14453 := by
  unfold price
  omega
end FiveExperts

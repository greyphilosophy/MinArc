import Std

namespace MinArc.LogFeedback

-- Twice the mass assigned to the observed outcome, out of 65536.
def mass (p : Nat) (bit : Bool) :=
  if bit then 2*p+1 else 65536-(2*p+1)

theorem interior (p : Nat) (hp : p < 32768) (bit : Bool) :
    0 < mass p bit ∧ mass p bit < 65536 := by
  cases bit <;> simp [mass] <;> omega

-- d log Pr(y)/dz for p=sigmoid(z), with the denominator cleared.
-- For bit one this is p(1-p)/p, and for zero -p(1-p)/(1-p).
def residual (n p : Int) (bit : Bool) := (if bit then n else 0) - p

theorem logistic (n p : Int) (bit : Bool) :
    residual n p bit * (if bit then p else n-p) =
    (if bit then p*(n-p) else -(p*(n-p))) := by
  cases bit <;> simp [residual, Int.mul_neg, Int.mul_comm]

-- The ascent score of log(m + a*d) is d/(m + a*d).
-- Compare at two gains by positive cross multiplication, before rounding.
theorem diminishing (m a b d : Int) (hab : a ≤ b)
    (_ha : 0 < m+a*d) (_hb : 0 < m+b*d) :
    d*(m+a*d) ≤ d*(m+b*d) := by
  simp only [Int.mul_add, Int.mul_left_comm d a, Int.mul_left_comm d b]
  exact Int.add_le_add_left (Int.mul_le_mul_of_nonneg_right hab (by
    by_cases hd : 0 ≤ d
    · exact Int.mul_nonneg hd hd
    · simpa only [Int.neg_mul, Int.mul_neg, Int.neg_neg] using Int.mul_nonneg (show 0 ≤ -d by omega) (show 0 ≤ -d by omega))) _

def clip (a : Int) := max (-32768) (min 32768 a)

def nextGain (a delta m : Int) (bit : Bool) :=
  clip (a + Int.tdiv ((if bit then 1 else -1)*delta*4096) (max 1 m))

theorem bounded (a delta m : Int) (bit : Bool) :
    -32768 ≤ nextGain a delta m bit ∧ nextGain a delta m bit ≤ 32768 := by
  unfold nextGain clip
  omega

-- For recurring observed symbols the integer step cannot move opposite
-- the score. It can stay put through saturation or rounding.
theorem direction (a delta m : Int) (bit : Bool)
    (lo : -32768 ≤ a) (hi : a ≤ 32768) :
    let d := (if bit then 1 else -1)*delta
    (0 ≤ d → a ≤ nextGain a delta m bit) ∧
    (d ≤ 0 → nextGain a delta m bit ≤ a) := by
  dsimp [nextGain, clip]
  generalize (if bit then (1:Int) else -1)*delta = d
  have hm : 0 ≤ max 1 m := by omega
  constructor
  · intro h
    have := Int.tdiv_nonneg (show 0 ≤ d*4096 by omega) hm
    omega
  · intro h
    have := Int.tdiv_nonneg (show 0 ≤ -(d*4096) by omega) hm
    rw [Int.neg_tdiv] at this
    omega

-- At most three peaks, each contributing two weights of absolute value
-- ≤ 8192 times activations of absolute value ≤ 8. The two truncations
-- and Q15 gain never increase the absolute magnitude of a correction.
theorem rangeGuard (p n room delta : Nat)
    (hp : p < n) (left : room ≤ p) (right : room ≤ n-p)
    (h : delta*32768 ≤ (6*8192*8/128)*room) :
    delta ≤ p ∧ p+delta < n := by
  omega

end MinArc.LogFeedback

import Std
namespace Correction

-- Integer interface around a nonlinear hidden layer. The square-root
-- implementation and floating-point rounding are empirical obligations.
def clip (w : Int) := max (-127) (min 127 w)
theorem signedByte (w : Int) : -127 ≤ clip w ∧ clip w ≤ 127 := by
  unfold clip
  omega

def dot : List (Int × Int) → Int
  | [] => 0
  | (w,h)::xs => w*h + dot xs

def score (activate : Int → Int) (xs : List (Int × Int)) :=
  dot (xs.map fun p => (clip p.1, activate p.2))
theorem zeroUnit (act : Int → Int) (v : Int) (xs : List (Int × Int)) :
    score act ((0,v)::xs) = score act xs := by
  have h : clip 0 = 0 := by decide
  simp [score,h,dot]

-- A state may include hashed cells and all four moving averages.
def state {S : Type} (update : S → Bool → S) (init : S) (past : List Bool) :=
  past.foldl update init
theorem causal {S : Type} (step : S → Bool → S) (init : S) (past : List Bool)
    (bit : Bool) (emit : S → Nat) :
    (emit (state step init past), step (state step init past) bit) =
    (emit (state step init past), state step init (past ++ [bit])) := by
  simp [state,List.foldl_append]

def average (a e denom : Int) := a + (e-a)/denom
theorem stable (a denom : Int) : average a a denom = a := by simp [average]

-- Twice the local loss along a scalar direction, in scaled units.
def loss (h g w : Int) := h*w*w - 2*g*w
theorem stationary (h g w d : Int) (normal : h*w=g) (positive : 0≤h) :
    loss h g w ≤ loss h g (w+d) := by
  subst g
  have sq : 0 ≤ d*d := by
    by_cases hd : 0 ≤ d
    · exact Int.mul_nonneg hd hd
    · have hn : 0 ≤ -d := by omega
      simpa only [Int.neg_mul_neg] using Int.mul_nonneg hn hn
  have nn : 0 ≤ h*(d*d) := Int.mul_nonneg positive sq
  have eq : loss h (h*w) (w+d) = loss h (h*w) w + h*(d*d) := by
    unfold loss
    simp only [Int.mul_add,Int.add_mul,Int.mul_assoc,Int.sub_eq_add_neg,Int.neg_add]
    rw [Int.mul_comm d w]
    omega
  omega

-- Distillation projects the teacher onto a retained direction. A zero
-- residual in that direction satisfies the normal equation above.
theorem projected (h target w d : Int) (orthogonal : target-h*w=0)
    (positive : 0≤h) : loss h target w ≤ loss h target (w+d) :=
  stationary h target w d (by omega) positive

def price (reader main : Nat) := 1004+85+reader+main+4573+37781+18275-4
theorem profitable (r m : Nat) : price r m < price 13209 496418 ↔
    r + m < 13209 + 496418 := by unfold price; omega

end Correction

namespace Correction
-- For real-valued probabilities the deployed nonlinear correction is
-- p + p*(1-p)*d, where |d| <= 1. Bound its scaled integer analogue.
theorem boundedCorrection (p q : Nat) (d : Int) (small : -1 ≤ d ∧ d ≤ 1) :
    let r := (p:Int)*(p+q : Int) + (p:Int)*q*d
    0 ≤ r ∧ r ≤ ((p:Int)+q)*((p:Int)+q) := by
  have pq : (0:Int) ≤ (p:Int)*q := Int.mul_nonneg (by omega) (by omega)
  have pp : (0:Int) ≤ (p:Int)*p := Int.mul_nonneg (by omega) (by omega)
  have qq : (0:Int) ≤ (q:Int)*q := Int.mul_nonneg (by omega) (by omega)
  have lower := Int.mul_le_mul_of_nonneg_left small.1 pq
  have upper := Int.mul_le_mul_of_nonneg_left small.2 pq
  dsimp
  simp only [Int.mul_add, Int.add_mul, Int.mul_comm (q:Int) (p:Int)]
  simp only [Int.mul_neg, Int.mul_one] at lower upper
  omega

-- Least-squares projection identity, one omitted channel. The error
-- cross term is zero when the teacher residual is orthogonal.
theorem projection (a b residual : Int) (orthogonal : residual*b=0) :
    (residual+b)*(residual+b)+a = residual*residual + b*b + a := by
  rw [Int.add_mul,Int.mul_add,Int.mul_add,Int.mul_comm b residual,orthogonal]
  omega

-- If the learned weight is zero, removing the unit from a fixed
-- feature vector preserves the score. Refit/replay is needed when
-- pruning changes which cells collide.
theorem prune (xs : List (Int × Int)) :
    dot (xs.filter (fun x => x.1 != 0)) = dot xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rcases x with ⟨w,h⟩
    by_cases e : w=0
    · simp [List.filter, dot, e, ih]
    · have ok : (w != 0) = true := by simp [e]
      simp [List.filter, dot, ok, ih]
end Correction

namespace Correction
-- Supplied whole-binary measurements. test_neural binds the receipt to these pairs.
def prices := [price 13209 496418, price 13581 496260, price 13482 496296, price 13383 496411]
theorem measured : 571341 ∈ prices ∧ ∀ x ∈ prices, 571341 ≤ x := by decide
theorem neuralOnly : 571492 ∈ prices.tail ∧ ∀ x ∈ prices.tail, 571492 ≤ x := by decide
end Correction

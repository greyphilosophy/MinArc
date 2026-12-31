import Std

namespace Successors

-- Counts include multiplicities, but not the smoothing mass.
def prior (total : Nat) := 1 + total / 8

theorem adaptive (n : Nat) (h : n ≤ 512) :
    0 < prior n ∧ prior n ≤ 65 ∧ prior n ≤ prior (n+1) := by
  unfold prior
  omega

-- Age zero is the last completed write.
def slot (cursor depth age : Nat) := (cursor + depth - (age+1)) % depth

theorem bounded (cursor depth age : Nat) (h : age < depth) :
    slot cursor depth age < depth :=
  Nat.mod_lt _ (by omega)

theorem latest (cursor depth : Nat) (h : depth > 0) :
    slot (cursor+1) depth 0 = cursor % depth := by
  unfold slot
  rw [show cursor + 1 + depth - (0+1) = cursor + depth by omega]
  simp

def weight (age depth : Nat) := if age < depth/4 then 2 else 1

theorem recency (a b d : Nat) (h : a ≤ b) :
    weight b d ≤ weight a d ∧ weight a d ≤ 2 := by
  unfold weight
  split <;> split <;> omega

-- Signed difference of absolute errors favors bank one when positive.
def loss (q : Int) (y : Bool) := if y then 4096-q else q
def update (a p q : Int) (y : Bool) :=
  a + ((if y then q-p else -(q-p)) - a.tdiv 64)

theorem credit (a p q : Int) (y : Bool) :
    update a p q y = a - a.tdiv 64 + (loss p y - loss q y) := by
  cases y <;> simp [update, loss] <;> omega

theorem disjoint (x z : Nat) (h : x < 256) (g : z < 256) :
    x ≠ 256 + z ∧ 256 + z < 512 := by omega

def score (ones total smooth base : Nat) :=
  (4096*ones + 2*smooth*base)/(total+2*smooth)

theorem sharedEmpty (s b : Nat) (h : 0 < s) : score 0 0 s b = b := by
  simp [score, Nat.mul_div_cancel_left _ (show 0 < 2*s by omega)]

theorem sharedBound (a t s b : Nat) (ha : a ≤ t) (hs : 0 < s) (hb : b < 4096) :
    score a t s b < 4096 := by
  have m := Nat.mul_lt_mul_of_pos_left hb (show 0 < 2*s by omega)
  unfold score
  apply (Nat.div_lt_iff_lt_mul (show 0 < t + 2*s by omega)).mpr
  omega

theorem numeratorFits (a s b : Nat) (ha : a ≤ 512) (hs : s ≤ 65) (hb : b < 4096) :
    4096*a + 2*s*b < 2^32 := by
  have h := Nat.mul_le_mul (show 2*s ≤ 130 by omega) (show b ≤ 4095 by omega)
  omega

-- The stored value carries the leading one. Blank slots can never match.
theorem blank (pre shift : Nat) (p : pre > 0) :
    (0 / 2^shift) / 2 ≠ pre := by simp; omega

theorem completed (pre y : Nat) (lo : 128 ≤ pre) (hi : pre < 256)
    (bit : y < 2) : 256 ≤ 2*pre+y ∧ 2*pre+y < 512 ∧
    (2*pre+y)/2 = pre ∧ (2*pre+y)%2 = y := by omega

theorem updateBound (a p q : Int) (y : Bool)
    (h : -262144 ≤ a ∧ a ≤ 262144) (hp : 0 ≤ p ∧ p < 4096)
    (hq : 0 ≤ q ∧ q < 4096) :
    -262144 ≤ update a p q y ∧ update a p q y ≤ 262144 := by
  cases a <;> cases y <;> simp [update, Int.tdiv] at * <;> omega

end Successors

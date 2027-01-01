import Init

namespace MixedRuns

-- Count divisions by a,b,a,b,... . A natural length cannot reach
-- the next boundary after 32 divisions when every radix is at least 2
-- and the input fits an unsigned 32-bit word.
def bucket (n a b : Nat) : Nat → Nat
  | 0 => 0
  | t+1 => if n < a then 0 else 1 + bucket (n/a) b a t

def boundary (a b : Nat) : Nat → Nat
  | 0 => 1
  | i+1 => a * boundary b a i

theorem growth (a b i : Nat) (ha : 2 ≤ a) (hb : 2 ≤ b) :
    2^i ≤ boundary a b i := by
  induction i generalizing a b with
  | zero => simp [boundary]
  | succ i ih =>
    rw [boundary, Nat.pow_succ, Nat.mul_comm _ 2]
    exact Nat.mul_le_mul ha (ih b a hb ha)

theorem threshold (a b n i fuel : Nat) (ha : 2 ≤ a) (hb : 2 ≤ b)
    (hi : i ≤ fuel) (hn : 0 < n) :
    i ≤ bucket n a b fuel ↔ boundary a b i ≤ n := by
  induction i generalizing a b n fuel with
  | zero => simp [boundary]; omega
  | succ i ih =>
    cases fuel with
    | zero => omega
    | succ t =>
      rw [bucket, boundary]

      have pos : 0 < a := by omega
      rw [Nat.mul_comm a, ← Nat.le_div_iff_mul_le pos]
      split
      · have h := growth b a i hb ha
        have hpos : 0 < 2^i := Nat.pow_pos (by decide)
        have : n/a = 0 := Nat.div_eq_of_lt (by assumption)
        omega
      · have e := ih b a (n/a) t hb ha (by omega) (Nat.div_pos (by omega) pos)
        omega

theorem indexSafe (a b n k : Nat) (ha : 2 ≤ a) (hb : 2 ≤ b)
    (hn : 0 < n) (fit : n < 2^32) (hk : k < 8) :
    1+8*bucket n a b 32+k+256 < 1024 := by
  have h := threshold a b n 32 32 ha hb (by decide) hn
  have g := growth a b 32 ha hb
  omega

def advance (length prev byte : Nat) : Nat :=
  if prev = byte then length+1 else 1

theorem runUpdate (length prev byte : Nat) :
    1 ≤ advance length prev byte ∧ advance length prev byte ≤ length+1 := by
  unfold advance
  split <;> omega

-- The magnitude of the signed correction is computed with truncation
-- toward zero, so it is enough to bound the unsigned magnitude.
def step (q w : Nat) := min q (32767-q) * w / 1048576

theorem bounded (q w : Nat) (hq : q ≤ 32767) (hw : w ≤ 1048576) :
    step q w ≤ q ∧ q + step q w ≤ 32767 := by
  have m := Nat.mul_le_mul_left (min q (32767-q)) hw
  unfold step
  omega

theorem complement (p : Nat) (hp : p ≤ 32767) :
    32767-(32767-p) = p := by omega

example : [1,2,511,512,1023,1024].map (fun n => bucket n 2 256 32)
    = [0,1,1,2,2,3] := by decide

def clamp (w : Int) := max (-1048576) (min 1048576 w)

def update (w : Int) (q : Nat) (matchesBit : Bool) : Int :=
  clamp (w + Int.tdiv ((if matchesBit then 32767 else 0) - (q : Int)) 4)

theorem updateBound (w : Int) (q : Nat) (hit : Bool) :
    (update w q hit).natAbs ≤ 1048576 := by
  unfold update clamp
  omega

def adjust (q : Nat) (w : Int) :=
  if w < 0 then q - step q w.natAbs else q + step q w.natAbs

theorem adjustBound (q : Nat) (w : Int) (hq : q ≤ 32767)
    (hw : w.natAbs ≤ 1048576) : adjust q w ≤ 32767 := by
  have := bounded q w.natAbs hq hw
  unfold adjust
  split <;> omega

-- No correction can apply on the first byte or after a prefix mismatch.
def predict (p length node previous k : Nat) (w : Int) :=
  if length = 0 ∨ previous / 2^(k+1) ≠ node - 2^(7-k) then p
  else if previous / 2^k % 2 = 1 then adjust p w
  else 32767 - adjust (32767-p) w

theorem causalGate (p length node previous k : Nat) (w : Int)
    (h : length = 0 ∨ previous / 2^(k+1) ≠ node - 2^(7-k)) :
    predict p length node previous k w = p := by simp [predict,h]

theorem validForecast (p length node previous k : Nat) (w : Int)
    (hp : p ≤ 32767) (hw : w.natAbs ≤ 1048576) :
    predict p length node previous k w ≤ 32767 := by
  unfold predict
  split
  · exact hp
  split
  · exact adjustBound p w hp hw
  · omega

end MixedRuns

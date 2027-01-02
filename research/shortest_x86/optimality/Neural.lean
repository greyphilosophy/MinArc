import Init
import Init.Omega

namespace NeuralFloor

-- A deterministic hidden stack of any width preserves forced equalities.
theorem bottleneck {X H Y : Type} (hidden : X → H) (head : H → Y)
    {a b : X} (h : a = b) : head (hidden a) = head (hidden b) := by rw [h]

-- Disjoint opposite labels in a cell force this many wrong hard decisions.
theorem mistakes (zeros ones : Nat) (guess : Bool) :
    min zeros ones ≤ (if guess then zeros else ones) := by
  cases guess <;> simp <;> omega

-- Integer hidden readout. Each summand is bounded after activation and
-- weight scaling. Bias and every skip connection must be included.
theorem readout (xs : List Nat) (cap : Nat) (h : ∀ x ∈ xs, x ≤ cap) :
    xs.sum ≤ xs.length * cap := by
  induction xs with
  | nil => simp
  | cons a as ih =>
    simp only [List.sum_cons, List.length_cons, Nat.succ_mul]
    have ha := h a (by simp)
    have hb := ih (fun x hx => h x (by simp [hx]))
    omega

-- Inclusive U32 split. The odd Q16 numerator p is for outcome one.
-- mid = lo + q. Each child costs at most one extra numerator unit.
theorem split (w p q : Nat) (wide : 65536 ≤ w) (hp : p ≤ 65536)
    (lo : q * 65536 ≤ (w-1)*p) (hi : (w-1)*p < (q+1)*65536) :
    (q+1)*65536 ≤ w*(p+1) ∧ (w-1-q)*65536 ≤ w*(65536-p+1) := by
  have hw : (w-1)*p + p = w*p := by
    rw [← Nat.succ_mul, show (w-1).succ = w by omega]
  have hd : w*(65536-p) + w*p = w*65536 := by
    rw [← Nat.mul_add, Nat.sub_add_cancel hp]
  simp only [Nat.mul_add, Nat.mul_one] at *
  omega

-- Once no E1/E2/E3 shift applies, the interval spans a quarter.
theorem stable (lo hi : Nat) (a : lo < 2147483648) (b : 2147483648 ≤ hi)
    (c : lo < 1073741824 ∨ 3221225472 ≤ hi) :
    1073741824 ≤ hi+1-lo := by omega

-- Two opposing events with a common forecast have complementary factors.
theorem opposite (p : Nat) (hp : p ≤ 65536) :
    (p+1)*(65536-p+1) ≤ 32769*32769 := by
  let a := p+1
  let b := 65536-p+1
  change a*b ≤ 32769*32769
  have sum : a+b = 65538 := by unfold a b; omega
  by_cases h : a ≤ 32769
  · have z : b = 32769 + (32769-a) := by omega
    have k := Nat.mul_le_mul_right (32769-a) h
    rw [Nat.mul_sub] at k
    rw [z, Nat.mul_add, Nat.mul_sub]
    omega
  · have z : a = 32769 + (32769-b) := by omega
    have k := Nat.mul_le_mul_right (32769-b) (show b ≤ 32769 by omega)
    rw [Nat.mul_sub] at k
    rw [z, Nat.add_mul, Nat.mul_comm (32769-b), Nat.mul_sub, Nat.mul_comm 32769 b]
    omega

-- A certificate unit is 1/1024 bit. This check includes rounding slack.
set_option exponentiation.threshold 4096
theorem pairRate : (32769*32769)^1024 * 2^2047 ≤ (65536*65536)^1024 := by decide

-- Join rational contraction certificates without rounding intermediate costs.
def Charge (num den units : Nat) : Prop :=
  num^1024 * 2^units ≤ den^1024

theorem join {a b c d u v : Nat} (x : Charge a b u) (y : Charge c d v) :
    Charge (a*c) (b*d) (u+v) := by
  unfold Charge at *
  rw [Nat.mul_pow, Nat.mul_pow, Nat.pow_add]
  calc
    _ = (a^1024 * 2^u) * (c^1024 * 2^v) := by ac_rfl
    _ ≤ _ := Nat.mul_le_mul x y

theorem paired (p : Nat) (hp : p ≤ 65536) :
    Charge ((p+1)*(65536-p+1)) (65536*65536) 2047 := by
  exact Nat.le_trans (Nat.mul_le_mul_right _ (Nat.pow_le_pow_left (opposite p hp) _)) pairRate

-- Aggregate width inequality after shifts, then finish() emits shifts+2
-- bits including any pending E3 bits before byte padding.
theorem stream (num den units shifts bytes : Nat) (pos : den > 0)
    (h : Charge num den units) (width : den ≤ num * 2^(shifts+2))
    (finish : shifts+2 ≤ bytes*8) : (units+8191)/8192 ≤ bytes := by
  have hw := Nat.pow_le_pow_left width 1024
  rw [Nat.mul_pow, ← Nat.pow_mul] at hw
  have hpos : 0 < num := by
    apply Classical.byContradiction
    intro hn
    have hz : num = 0 := by omega
    simp [hz] at width
    omega
  have k := Nat.le_of_mul_le_mul_left (Nat.le_trans h hw) (Nat.pow_pos hpos)
  have r := (Nat.pow_le_pow_iff_right (by decide : 1 < (2:Nat))).mp k
  omega

theorem prune (units overhead incumbent bytes : Nat)
    (lower : (units+8191)/8192 ≤ bytes)
    (cut : incumbent ≤ overhead + (units+8191)/8192) :
    ¬ overhead + bytes < incumbent := by omega

-- Collapse two consecutive ranges of events, preserving total shifts.
theorem telescope {a b c n m d e r s : Nat} (hb : b > 0)
    (x : b*d ≤ a*n*2^r) (y : c*e ≤ b*m*2^s) :
    c*(d*e) ≤ a*(n*m)*2^(r+s) := by
  apply Nat.le_of_mul_le_mul_left _ hb
  rw [Nat.pow_add]
  calc
    _ = (b*d)*(c*e) := by ac_rfl
    _ ≤ (a*n*2^r)*(b*m*2^s) := Nat.mul_le_mul x y
    _ = _ := by ac_rfl

theorem endpoints {n d r final : Nat}
    (h : final*d ≤ 4294967296*n*2^r) (wide : 1073741824 ≤ final) :
    d ≤ n*2^(r+2) := by
  apply Nat.le_of_mul_le_mul_left _ (by decide : 0 < 1073741824)
  rw [Nat.pow_add, show (2:Nat)^2 = 4 by decide]
  calc
    _ ≤ final*d := Nat.mul_le_mul_right d wide
    _ ≤ _ := h
    _ = _ := by rw [show 4294967296 = 1073741824*4 by decide]; ac_rfl

theorem repeated {a b u : Nat} (h : Charge a b u) (n : Nat) :
    Charge (a^n) (b^n) (u*n) := by
  induction n with
  | zero => simp [Charge]
  | succ n ih =>
    rw [Nat.pow_succ, Nat.pow_succ, Nat.mul_succ]
    exact join ih h

-- Head cap bounds either class in Q16, with one extra unit for splitting.
theorem clipped {xs : List Nat} {width cap bias factor units : Nat}
    (size : xs.length ≤ width) (h : ∀ x ∈ xs, x ≤ cap)
    (bound : factor ≤ 32768 + bias + xs.sum + 1)
    (rate : Charge (32768 + bias + width*cap + 1) 65536 units) :
    Charge factor 65536 units := by
  have hs := Nat.le_trans (readout xs cap h) (Nat.mul_le_mul_right cap size)
  have hf : factor ≤ 32768 + bias + width*cap + 1 := by omega
  exact Nat.le_trans (Nat.mul_le_mul_right _ (Nat.pow_le_pow_left hf _)) rate

-- The factors can be permuted after multiplying the interval inequalities.
-- Supply disjoint pairs first and charge leftover events separately.
theorem combined {pairNum pairDen singleNum singleDen pairs singles u shifts bytes : Nat}
    (a : Charge pairNum pairDen (2047*pairs))
    (b : Charge singleNum singleDen (u*singles))
    (pos : 0 < pairDen*singleDen)
    (width : pairDen*singleDen ≤ pairNum*singleNum * 2^(shifts+2))
    (finish : shifts+2 ≤ bytes*8) :
    (2047*pairs + u*singles + 8191)/8192 ≤ bytes :=
  stream _ _ _ _ _ pos (join a b) width finish

def factors : List Nat → Nat
  | [] => 1
  | p :: ps => ((p+1)*(65536-p+1))*factors ps

theorem pairList (ps : List Nat) (h : ∀ p ∈ ps, p ≤ 65536) :
    Charge (factors ps) ((65536*65536)^ps.length) (2047*ps.length) := by
  induction ps with
  | nil => simp [Charge, factors]
  | cons p ps ih =>
    rw [factors, List.length_cons, Nat.pow_succ, Nat.mul_succ 2047 ps.length,
        Nat.mul_comm ((65536*65536)^ps.length), Nat.add_comm (2047*ps.length) 2047]
    exact join (paired p (h p (by simp))) (ih (fun x hx => h x (by simp [hx])))

-- Closed benchmark checks, conditional on the measured cell counts.
theorem book8 : (2047*1065526+8191)/8192 = 266252 ∧ 262216 < 266252 := by decide
theorem bookBlock : (2047*1043527+8191)/8192 = 260755 := by decide
theorem head32 : Charge 36865 65536 849 := by unfold Charge; decide
theorem head64 : Charge 40961 65536 694 := by unfold Charge; decide
theorem head128 : Charge 49153 65536 424 := by unfold Charge; decide

theorem book9 : (2047*1014344+8191)/8192 = 253463 := by decide
theorem joint8 : (2047*4547322+8191)/8192 = 1136276 := by decide
theorem adaptive128 : (424*6150168+8191)/8192 = 318320 := by decide

end NeuralFloor

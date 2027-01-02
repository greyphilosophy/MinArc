import Std

namespace MinArc.Evidence

-- State after replacing the initial zero sentinel by an equal prior.
def mix (w a b : Nat) := ((65536-w)*a + w*b + 32768) / 65536
def like (a : Nat) (y : Bool) := 2 * (if y then a else 32767-a) + 1
def mass (w a b : Nat) (y : Bool) :=
  w * like b y + (65536-w) * like a y
def roundWeight (n d : Nat) := (65536*n + d/2) / d
def update (w a b : Nat) (y : Bool) :=
  max 1 (min 65535 (roundWeight (w * like b y) (mass w a b y)))

theorem binSafe (w a b : Nat) (hw : w ≤ 65535) (ha : a ≤ 32767) (hb : b ≤ 32767) :
    (65536-w)*a + w*b + 32768 < 2^32 ∧ mix w a b ≤ 32767 := by
  have := Nat.mul_le_mul_left (65536-w) ha
  have := Nat.mul_le_mul_left w hb
  unfold mix
  omega

theorem bounds (a : Nat) (y : Bool) (ha : a ≤ 32767) :
    1 ≤ like a y ∧ like a y ≤ 65535 := by
  cases y <;> simp [like] <;> omega

theorem safe (w a b : Nat) (y : Bool) (hw : w ≤ 65535)
    (ha : a ≤ 32767) (hb : b ≤ 32767) :
    65536 ≤ mass w a b y ∧ mass w a b y < 2^32 ∧
    65536 * (w * like b y) + mass w a b y / 2 < 2^64 ∧
    roundWeight (w * like b y) (mass w a b y) ≤ 65536 := by
  have := Nat.mul_le_mul_left (65536-w) (bounds a y ha).1
  have := Nat.mul_le_mul_left (65536-w) (bounds a y ha).2
  have := Nat.mul_le_mul_left w (bounds b y hb).1
  have := Nat.mul_le_mul_left w (bounds b y hb).2
  unfold roundWeight mass
  refine ⟨by omega, by omega, by omega, Nat.le_of_lt_succ ?_⟩
  apply (Nat.div_lt_iff_lt_mul (by omega)).2
  omega

theorem interior (w a b : Nat) (y : Bool) :
    1 ≤ update w a b y ∧ update w a b y ≤ 65535 := by
  unfold update
  omega

-- Strictly better evidence cannot reduce the rival's share, even at saturation.
theorem supports (w a b : Nat) (y : Bool) (lo : 1 ≤ w) (hi : w ≤ 65535)
    (h : like a y ≤ like b y) : w ≤ update w a b y := by
  have hd : 0 < mass w a b y := by
    unfold mass like
    exact Nat.add_pos_left (Nat.mul_pos lo (Nat.succ_pos _)) _
  have h1 : mass w a b y ≤ 65536 * like b y := by
    unfold mass
    apply Nat.le_trans (Nat.add_le_add_left (Nat.mul_le_mul_left (65536-w) h) _)
    rw [← Nat.add_mul, Nat.add_sub_of_le (by omega)]
    exact Nat.le_refl _
  have h2 : w ≤ roundWeight (w * like b y) (mass w a b y) := by
    apply (Nat.le_div_iff_mul_le hd).2
    apply Nat.le_trans (Nat.mul_le_mul_left w h1)
    rw [Nat.mul_left_comm]
    omega
  unfold update
  omega


-- Nearest integer, ties upward, before saturation.
theorem nearest (n d : Nat) (hd : 0 < d) :
    2 * (roundWeight n d * d) ≤ 2 * (65536*n) + d ∧
    2 * (65536*n) ≤ 2 * (roundWeight n d * d) + d := by
  unfold roundWeight
  have h := Nat.div_add_mod (65536*n+d/2) d
  rw [Nat.mul_comm d] at h
  have := Nat.mod_lt (65536*n+d/2) hd
  omega

theorem opposes (w a b : Nat) (y : Bool) (lo : 1 ≤ w) (hi : w ≤ 65535)
    (h : like b y ≤ like a y) : update w a b y ≤ w := by
  have hd : 0 < mass w a b y := by
    unfold mass like
    exact Nat.add_pos_left (Nat.mul_pos lo (Nat.succ_pos _)) _
  have h1 : 65536 * like b y ≤ mass w a b y := by
    unfold mass
    have he : w * like b y + (65536-w)*like b y = 65536*like b y := by
      rw [← Nat.add_mul, Nat.add_sub_of_le (by omega)]
    exact he ▸ Nat.add_le_add_left (Nat.mul_le_mul_left (65536-w) h) (w*like b y)
  have h2 : roundWeight (w * like b y) (mass w a b y) ≤ w := by
    apply Nat.le_of_lt_succ
    apply (Nat.div_lt_iff_lt_mul hd).2
    rw [Nat.succ_mul w, Nat.mul_left_comm 65536]
    have := Nat.mul_le_mul_left w h1
    omega
  unfold update
  omega
end MinArc.Evidence

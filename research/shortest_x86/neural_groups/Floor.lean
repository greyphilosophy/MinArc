import Grouping

namespace NeuralGrouping

-- Inclusive E1/E2/E3 interval. At a normalized boundary the interval
-- straddles half, and is not contained in the middle two quarters.
def scale : Nat := 1073741824

theorem normalized (lo hi : Nat) (left : lo < 2147483648)
    (right : 2147483648 ≤ hi) (middle : lo < scale ∨ 3*scale ≤ hi) :
    scale ≤ hi+1-lo := by
  unfold scale at *
  omega

-- The integer split at floor((width-1)*odd/65536) includes the
-- cut in the one branch. Charge one count of rounding in either branch.
def factor (mass : Nat) := mass * 16384 + 1

theorem splitBound (width odd : Nat) (ok : scale ≤ width) (cap : odd ≤ 65536) :
    let one := (width-1)*odd / 65536 + 1
    one * scale ≤ width * factor odd ∧
      (width-one) * scale ≤ width * factor (65536-odd) := by
  have sub : (width-1)*odd + odd = width*odd := by
    rw [← Nat.succ_mul, Nat.succ_eq_add_one, Nat.sub_add_cancel (by unfold scale at ok; omega : 1 ≤ width)]
  have complement : width * (65536-odd) + width*odd = width * 65536 := by
    rw [← Nat.mul_add, Nat.sub_add_cancel cap]
  unfold scale at *
  simp only [factor, Nat.mul_add, ← Nat.mul_assoc, Nat.mul_one]
  omega

-- w is the normalized interval width, k counts renormalization shifts.
-- Store factors in reverse encounter order, since only their product matters.
inductive Lane : List Nat → Nat → Nat → Prop where
  | start : Lane [] (4*scale) 0
  | add {xs w k u m j} : Lane xs w k → m*scale ≤ w*u →
      Lane (u::xs) (m*2^j) (k+j)

theorem widths {xs w k} (p : Lane xs w k) :
    scale^xs.length * w ≤ 4*scale * likelihood xs * 2^k := by
  induction p with
  | start => simp [likelihood]
  | @add xs w k u m j _ split ih =>
    simp only [List.length_cons, Nat.pow_succ, likelihood, Nat.pow_add]
    calc
      _ = scale^xs.length * (m*scale) * 2^j := by ac_rfl
      _ ≤ scale^xs.length * (w*u) * 2^j :=
        Nat.mul_le_mul_right _ (Nat.mul_le_mul_left _ split)
      _ = scale^xs.length * w * u * 2^j := by ac_rfl
      _ ≤ 4*scale * likelihood xs * 2^k * u * 2^j :=
        Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ ih)
      _ = _ := by ac_rfl

def Covers (xs : List Nat) (bits : Nat) :=
  scale^xs.length ≤ likelihood xs * 2^bits

-- E3 pending bits are emitted later. Finishing emits two more bits,
-- followed by nonnegative padding to a byte boundary.
theorem terminated {xs w k bits} (p : Lane xs w k) (last : scale ≤ w)
    (finish : k+2 ≤ bits) : Covers xs bits := by
  unfold Covers
  apply Nat.le_of_mul_le_mul_right _ (by decide : 0 < scale)
  calc
    _ ≤ scale^xs.length * w := Nat.mul_le_mul_left _ last
    _ ≤ _ := widths p
    _ = likelihood xs * 2^(k+2) * scale := by rw [Nat.pow_add, show (2:Nat)^2 = 4 by decide]; ac_rfl
    _ ≤ _ := Nat.mul_le_mul_right _ (Nat.mul_le_mul_left _
      (Nat.pow_le_pow_right (by decide : 0 < 2) finish))

theorem likelihoodAppend (xs ys : List Nat) :
    likelihood (xs ++ ys) = likelihood xs * likelihood ys := by
  induction xs with
  | nil => simp [likelihood]
  | cons _ _ ih => simp [likelihood, ih, Nat.mul_assoc]

theorem join {xs ys a b} (x : Covers xs a) (y : Covers ys b) :
    Covers (xs ++ ys) (a+b) := by
  unfold Covers at *
  rw [List.length_append, likelihoodAppend, Nat.pow_add, Nat.pow_add]
  exact Nat.le_trans (Nat.mul_le_mul x y) (Nat.le_of_eq (by ac_rfl))

-- Fixed-point scan in floor.cpp rounds products upward, keeping at
-- most 33 bits of mantissa. No logarithms or floating point assumptions.
inductive Scan : List Nat → Nat → Nat → Prop where
  | init : Scan [] (2^31) 31
  | step {xs v e u next shift} : Scan xs v e →
      v*u*2^shift ≤ next*scale → Scan (u::xs) next (e+shift)

theorem upper {xs v e} (p : Scan xs v e) :
    likelihood xs * 2^e ≤ v * scale^xs.length := by
  induction p with
  | init => simp [likelihood]
  | @step xs v e u next shift _ round ih =>
    simp only [likelihood, List.length_cons, Nat.pow_succ, Nat.pow_add]
    calc
      _ = likelihood xs * 2^e * u * 2^shift := by ac_rfl
      _ ≤ v * scale^xs.length * u * 2^shift :=
        Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ ih)
      _ = v*u*2^shift * scale^xs.length := by ac_rfl
      _ ≤ next*scale * scale^xs.length := Nat.mul_le_mul_right _ round
      _ = _ := by ac_rfl

theorem permutationFloor {xs ys : List Nat} {v e bytes : Nat}
    (scan : Scan xs v e) (cap : v ≤ 2^32) (perm : xs.Perm ys)
    (coded : Covers ys (8*bytes)) : (e-32+7)/8 ≤ bytes := by
  unfold Covers at coded
  rw [← perm.length_eq, ← fixedPermutation perm] at coded
  have bound : 2^e ≤ 2^(32+8*bytes) := by
    apply Nat.le_of_mul_le_mul_left _ (Nat.pow_pos (by decide : 0 < scale) (n := xs.length))
    calc
      _ ≤ likelihood xs * 2^(8*bytes) * 2^e := Nat.mul_le_mul_right _ coded
      _ = likelihood xs * 2^e * 2^(8*bytes) := by ac_rfl
      _ ≤ v * scale^xs.length * 2^(8*bytes) := Nat.mul_le_mul_right _ (upper scan)
      _ ≤ 2^32 * scale^xs.length * 2^(8*bytes) :=
        Nat.mul_le_mul_right _ (Nat.mul_le_mul_right _ cap)
      _ = _ := by rw [Nat.pow_add]; ac_rfl
  have h := (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp bound
  omega

-- The trace scan and the reader transition checks are external inputs.
-- These hypotheses can also be used for an unenumerated order.
theorem calgaryFloor {xs ys : List Nat} {bytes : Nat}
    (scan : Scan xs 3601420975 3950119) (perm : xs.Perm ys)
    (coded : Covers ys (8*bytes)) : 493761 ≤ bytes := by
  have h := permutationFloor scan (by decide) perm coded
  omega

theorem staticInsufficient (main packed : Nat) (h : 493761 ≤ main)
    (expensive : 14449 ≤ packed) : 569579 ≤ cost main packed := by
  unfold cost
  omega

end NeuralGrouping

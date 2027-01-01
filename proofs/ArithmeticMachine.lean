import proofs.ArithmeticCoder
namespace MinArc.ArithmeticCoder.Machine

def splitWord (l h p : Nat) : BitVec 32 :=
  let span := BitVec.ofNat 64 h - BitVec.ofNat 64 l + 1
  let q := BitVec.ofNat 32 QUARTER - BitVec.ofNat 32 p
  BitVec.ofNat 32 l + ((span * q.zeroExtend 64) >>> 30).truncate 32

private theorem span_ok (l h : Nat) (le : l ≤ h) (w : h < 4294967296) :
    (BitVec.ofNat 64 h - BitVec.ofNat 64 l + 1).toNat = h-l+1 := by
  simp [BitVec.toNat_sub, BitVec.toNat_add]; omega

private theorem q_ok (k p : Nat) (b : p < k) (w : k < 4294967296) :
    ((BitVec.ofNat 32 k - BitVec.ofNat 32 p).zeroExtend 64).toNat = k-p := by
  simp [BitVec.toNat_sub]; omega

private theorem calc_ok (l : Nat) (x y : BitVec 64) (u v : Nat)
    (s : x.toNat = u) (q : y.toNat = v) (t : u*v < 2^64)
    (m : l + u*v/2^30 < 2^32) :
    (BitVec.ofNat 32 l + ((x*y) >>> 30).truncate 32).toNat = l + u*v/2^30 := by
  rw [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (show l < 2^32 by omega)]
  simp only [BitVec.truncate, BitVec.toNat_setWidth, BitVec.toNat_ushiftRight,
    BitVec.toNat_mul, s, q, Nat.mod_eq_of_lt t, Nat.shiftRight_eq_div_pow]
  rw [Nat.mod_eq_of_lt (show u*v/2^30 < 2^32 by omega), Nat.mod_eq_of_lt m]

theorem split_ok {l h p : Nat} (i : Inv l h) (a : 1 ≤ p) (b : p < QUARTER) :
    (splitWord l h p).toNat = mid l h p := by
  have m := (mid_interior i a b).2
  have t := mid_mul_no_u64_overflow (lo := l) i.2.2.1 b
  have hl := i.1
  have hh := i.2.1
  have hw := i.2.2.1
  have s := span_ok l h (by omega) hw
  have q := q_ok QUARTER p b (by decide)
  exact calc_ok l _ _ _ _ s q t (Nat.lt_of_le_of_lt m hw)

def branch (l h : Nat) : RenormKind :=
  if l / HALF = h / HALF then
    if l / HALF = 0 then .e1 else .e2
  else if l / QUARTER % 2 = 1 ∧ h / QUARTER % 2 = 0 then .e3 else .stop

theorem branch_ok {l h : Nat} (le : l ≤ h) (w : h < W32) :
    branch l h = classify l h := by
  unfold branch classify HALF QUARTER THREE_Q W32 at *
  repeat' first | rfl | omega | split

end MinArc.ArithmeticCoder.Machine

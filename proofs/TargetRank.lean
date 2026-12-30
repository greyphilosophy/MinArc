import Std

/-! A byte-aligned, zero-based rank. The binary shell code splits the
set of strings of given weight into those starting in zero and in one. -/
namespace MinArc.TargetRank

def bits (size : Nat) := if size ≤ 1 then 0 else (size-1).log2+1
def width (size : Nat) := (bits size+7)/8

theorem fits (size k : Nat) : bits size ≤ k ↔ size ≤ 2^k := by
  unfold bits
  split
  · have := Nat.two_pow_pos k
    omega
  · have p : size - 1 ≠ 0 := by omega
    have := Nat.log2_lt (k:=k) p
    omega

theorem byteFits (size k : Nat) : width size ≤ k ↔ size ≤ 2^(8*k) := by
  rw [← fits, width]
  omega

theorem singleton : width 1 = 0 := by decide
theorem empty (i : Nat) : ¬i < 0 := Nat.not_lt_zero i

-- Pascal's triangle with separate counts for the two symbols.
def ways : Nat → Nat → Nat
  | 0, _ => 1
  | _+1, 0 => 1
  | z+1, o+1 => ways z (o+1) + ways (z+1) o

theorem zeroRight (z : Nat) : ways z 0 = 1 := by cases z <;> simp [ways]

theorem pos (z o : Nat) : 0 < ways z o := by
  induction z generalizing o with
  | zero => simp [ways]
  | succ z ih =>
    cases o with
    | zero => simp [ways]
    | succ o => rw [ways]; have := ih (o+1); omega

theorem mass (z o : Nat) : 2 ^ min z o ≤ ways z o := by
  induction z generalizing o with
  | zero => simp [ways]
  | succ z ih =>
    cases o with
    | zero => simp [ways]
    | succ o =>
      have left : ways z o ≤ ways z (o+1) := by
        cases z <;> simp only [ways] <;> omega
      have right : ways z o ≤ ways (z+1) o := by
        cases o <;> simp only [ways, zeroRight] <;> omega
      rw [show min (z+1) (o+1) = min z o + 1 by omega, Nat.pow_succ, ways]
      have := ih o
      omega

theorem shellFloor (z o : Nat) : (min z o + 7)/8 ≤ width (ways z o) := by
  have h := Nat.le_trans (mass z o) ((fits _ _).mp (Nat.le_refl _))
  have bound : min z o ≤ bits (ways z o) := by
    apply Nat.le_of_not_gt
    intro bad
    have t := Nat.pow_le_pow_right (n:=2) (by decide) bad
    rw [Nat.pow_succ] at t
    have := Nat.two_pow_pos (bits (ways z o))
    omega
  unfold width
  omega

def zeros : List Bool → Nat
  | [] => 0
  | false :: t => zeros t + 1
  | true :: t => zeros t

def ones : List Bool → Nat
  | [] => 0
  | false :: t => ones t
  | true :: t => ones t + 1

def splitAtZero : Nat → Nat → Nat
  | 0, _ => 0
  | z+1, o => ways z o

def rank : List Bool → Nat
  | [] => 0
  | false :: t => rank t
  | true :: t => splitAtZero (zeros t) (ones t+1) + rank t

def unrank : Nat → Nat → Nat → Nat → List Bool
  | 0, _, _, _ => []
  | fuel+1, z, o, i =>
    if i < splitAtZero z o then false :: unrank fuel (z-1) o i
    else true :: unrank fuel z (o-1) (i - splitAtZero z o)

theorem rankFits (s : List Bool) : rank s < ways (zeros s) (ones s) := by
  induction s with
  | nil => simp [rank, ways, zeros, ones]
  | cons b t ih =>
    cases b
    · simp only [rank, zeros, ones]
      cases h : ones t <;> rw [h] at ih
      · simpa only [zeroRight] using ih
      · rw [ways]; omega
    · simp only [rank, zeros, ones]
      cases h : zeros t <;> rw [h] at ih
      · simpa [splitAtZero, ways] using ih
      · rw [splitAtZero, ways]; omega

theorem roundTrip (s : List Bool) :
    unrank s.length (zeros s) (ones s) (rank s) = s := by
  induction s with
  | nil => rfl
  | cons b t ih =>
    cases b
    · simp only [List.length_cons, zeros, ones, rank, unrank, splitAtZero,
        if_pos (rankFits t), Nat.add_sub_cancel, ih]
    · simp only [List.length_cons, zeros, ones, rank, unrank,
        if_neg (Nat.not_lt_of_ge (Nat.le_add_right _ _)), Nat.add_sub_cancel,
        Nat.add_sub_cancel_left, ih]

theorem rankInjective (a b : List Bool) (len : a.length = b.length)
    (z : zeros a = zeros b) (o : ones a = ones b) (same : rank a = rank b) : a = b := by
  have h := roundTrip a
  rw [len,z,o,same,roundTrip] at h
  exact h.symm


-- Count the zero branch by the same exact division used by the codec.
theorem ratio (z o : Nat) : ways (z+1) o * (z+1) = ways z o * (z+1+o) := by
  induction z generalizing o with
  | zero =>
    induction o with
    | zero => simp [ways]
    | succ o ih =>
      simp [ways] at ih ⊢
      omega
  | succ z ih =>
    induction o with
    | zero => simp [ways]
    | succ o prev =>
      have h := ih (o+1)
      rw [show z+1+(o+1) = z+1+1+o by omega] at h
      rw [ways, Nat.add_mul, prev, Nat.mul_succ (ways (z+1) (o+1)) (z+1),
          h, show z+1+1+(o+1) = (z+1+1+o)+1 by omega, Nat.mul_succ]
      rw [Nat.add_right_comm, ← Nat.add_mul, ways]

theorem zeroBranch (z o : Nat) :
    ways (z+1) o * (z+1) / (z+1+o) = ways z o := by
  rw [ratio, Nat.mul_div_cancel _ (by omega)]

def fast (o : Nat) : Nat → Nat
  | 0 => 1
  | z+1 => fast o z * (z+1+o) / (z+1)

theorem fast_eq (o z : Nat) : fast o z = ways z o := by
  induction z with
  | zero => simp [fast, ways]
  | succ z ih => rw [fast, ih, ← ratio, Nat.mul_div_cancel _ (by omega)]

end MinArc.TargetRank

import TimeFrequency

namespace MinArc.Spectral.TimeFrequency

-- The ring stores a prefix at every 64th decision. Read the oldest slot
-- before overwriting it when the longest window wraps.
def prefixAt (x : Signal) (frame : Nat) := block x 0 (frame*64)

theorem prefixDifference (x : Signal) (f span : Nat) (ready : span ≤ f) :
    prefixAt x f - prefixAt x (f-span) = block x ((f-span)*64) (span*64) := by
  have h := split x 0 ((f-span)*64) (span*64)
  rw [show (f-span)*64+span*64 = f*64 by omega,Nat.zero_add] at h
  unfold prefixAt
  omega

theorem retained (f span j : Nat) (warm : span ≤ f) (cap : span ≤ 16)
    (later : f-span < j) (earlier : j < f) :
    j%16 ≠ (f-span)%16 := by omega

theorem sampleBound (x : Signal) (k q t : Nat)
    (e : -65536 ≤ x t ∧ x t ≤ 65536) :
    -524288 ≤ sample x k q t ∧ sample x k q t ≤ 524288 := by
  have lim : ∀ i : Fin 16, -8 ≤ cosine i.val ∧ cosine i.val ≤ 8 := by decide
  have a := lim ⟨(Hidden.phase t k+q)%16, by omega⟩
  simp only [cosine,Nat.mod_mod] at a
  have h : -8 ≤ cosine (Hidden.phase t k+q) ∧ cosine (Hidden.phase t k+q) ≤ 8 := a
  unfold sample
  by_cases pos : 0 ≤ x t
  · have l := Int.mul_le_mul_of_nonneg_left h.1 pos
    have u := Int.mul_le_mul_of_nonneg_left h.2 pos
    omega
  · have l := Int.mul_le_mul_of_nonneg_left h.1 (show 0 ≤ -x t by omega)
    have u := Int.mul_le_mul_of_nonneg_left h.2 (show 0 ≤ -x t by omega)
    simp only [Int.neg_mul] at l u
    omega

theorem windowBound (x : Signal) (k q s n : Nat)
    (e : ∀ t, -65536 ≤ x t ∧ x t ≤ 65536) (cap : n ≤ 1024) :
    -536870912 ≤ coefficient x k q s n ∧ coefficient x k q s n ≤ 536870912 := by
  have aux (m : Nat) :
      -(m:Int)*524288 ≤ block (sample x k q) s m ∧
      block (sample x k q) s m ≤ (m:Int)*524288 := by
    induction m with
    | zero => simp [block]
    | succ m ih =>
      have h := sampleBound x k q (s+m) (e _)
      rw [block, Int.natCast_succ]
      omega
  have h := aux n
  unfold coefficient
  omega

-- Signed interpretation of the modular difference of two U32 snapshots.
def signed32 (z : Int) := (z+2147483648)%4294967296-2147483648

theorem exactWrap (a b : Int) (h : -536870912 ≤ a-b ∧ a-b ≤ 536870912) :
    signed32 (a%4294967296-b%4294967296) = a-b := by
  unfold signed32
  omega

theorem powerFits (a b : Int) (x : -536870912 ≤ a ∧ a ≤ 536870912)
    (y : -536870912 ≤ b ∧ b ≤ 536870912) : a*a + b*b < 9223372036854775808 := by
  have bound (v : Int) (h : -536870912 ≤ v ∧ v ≤ 536870912) :
      v*v ≤ 288230376151711744 := by
    have w := Int.mul_nonneg (show 0 ≤ 536870912-v by omega) (show 0 ≤ 536870912+v by omega)
    rw [Int.sub_mul, Int.mul_add, Int.mul_add, Int.mul_comm v 536870912] at w
    omega
  have ha := bound a x
  have hb := bound b y
  omega

end MinArc.Spectral.TimeFrequency

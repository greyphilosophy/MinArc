import proofs.ArithmeticIO
namespace MinArc.ArithmeticCoder.X86.Linked

private theorem low (v : Nat) : v &&& 1 = v % 2 :=
  Nat.and_two_pow_sub_one_eq_mod v 1

private theorem selected (v i : Nat) :
    v / 2^i % 2 = (v.testBit i).toNat := by
  rw [Nat.testBit_to_div_mod]
  by_cases h : v / 2^i % 2 = 1 <;> simp [h] <;> omega

theorem bit_load (p acc byte : Nat) (ha : acc < 2^31) :
    readNext p acc byte = acc*2 + (byte.testBit (7-p%8)).toNat := by
  unfold readNext
  rw [bitPos_eq,Nat.mod_eq_of_lt (show 7-p%8 < 32 by omega),low,selected]
  unfold W32
  cases byte.testBit (7-p%8) <;> simp <;> omega

theorem bit_store (p v i old j : Nat) (hi : i < 32) (hj : j < 8) :
    (insert p v i old).testBit j =
      (old.testBit j || (decide (j = 7-p%8) && v.testBit i)) := by
  unfold insert
  rw [Nat.testBit_or,bitPos_eq,Nat.mod_eq_of_lt (show 7-p%8 < 32 by omega),
    Nat.mod_eq_of_lt hi,low]
  rw [show 256 = 2^8 by decide, Nat.testBit_mod_two_pow,show W32 = 2^32 by decide,
    Nat.testBit_mod_two_pow,Nat.testBit_shiftLeft,show 2 = 2^1 by decide,
    Nat.testBit_mod_two_pow]
  have hk : j < 32 := by omega
  by_cases h : j = 7-p%8
  · have sub : j-(7-p%8) = 0 := by omega
    have ge : j ≥ 7-p%8 := by omega
    simp only [sub,hj,hk,ge,h,decide_true,Bool.true_and,Nat.testBit_zero]
    simp [Nat.testBit_to_div_mod,show 7-p%8 < 8 by omega,show 7-p%8 < 32 by omega]
  · by_cases g : j ≥ 7-p%8
    · have w : ¬ j-(7-p%8) < 1 := by omega
      simp [w,h]
    · simp [g,h]

theorem insert_recovers (p v i old : Nat) (hi : i < 32)
    (unused : ∀ j ≤ 7-p%8, old.testBit j = false) :
    readNext p 0 (insert p v i old) = (v.testBit i).toNat ∧
    ∀ j < 7-p%8, (insert p v i old).testBit j = false := by
  constructor
  · rw [bit_load _ _ _ (by decide),bit_store _ _ _ _ _ hi (by omega)]
    simp [unused _ (Nat.le_refl _)]
  · intro j h
    rw [bit_store _ _ _ _ _ hi (by omega),unused j (by omega)]
    simp [Nat.ne_of_lt h]

theorem alignment (p : Nat) : (p &&& 7 = 0) ↔ p % 8 = 0 := by
  rw [show 7 = 2^3-1 by decide,Nat.and_two_pow_sub_one_eq_mod]

theorem pending_decreases (z : Nat) (hz : z < W64) (a : 0 < z) :
    wrap (z+W64-1) = z-1 ∧ z-1 < z := by
  rw [wrap_eq]
  unfold W64 at *
  omega

theorem no_wrap (z : Nat) (hz : z+1 < W64) :
    (z+1)%W64 = z+1 := Nat.mod_eq_of_lt hz

end MinArc.ArithmeticCoder.X86.Linked

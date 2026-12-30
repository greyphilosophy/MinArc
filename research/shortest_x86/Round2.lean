import Std

namespace ExpertLayer

-- The captured low bit is discarded before any model is evaluated.
theorem hidden (p : Nat) (y : Fin 2) : (2*p+y.val)/2 = p := by omega

-- In exact arithmetic a multiplicative odds correction of one
-- reproduces the half-slot teacher probability after quantization.
def level (p gain unit : Nat) :=
  let a := (2*p+1)*gain
  4096*a / (a+(8191-2*p)*unit)

theorem neutral (p : Nat) (hp : p < 4096) : level p 1 1 = p := by
  have h : 2*p+1+(8191-2*p)=8192 := by omega
  simp only [level, Nat.mul_one,h]
  omega

theorem levelBound (p gain unit : Nat) (hp : p < 4096)
    (hg : gain > 0) (hu : unit > 0) : level p gain unit < 4096 := by
  have h : 0 < (8191-2*p)*unit := Nat.mul_pos (by omega) hu
  have hz : 0 < (2*p+1)*gain := Nat.mul_pos (by omega) hg
  unfold level
  apply (Nat.div_lt_iff_lt_mul (by omega)).2
  omega

-- Slots used by the six contextual weight banks are disjoint.
theorem slots (order pref failures history : Nat) (o : order < 256)
    (c : pref < 256) (f : failures < 32) (h : history < 256)
    (b : Fin 2) (last : Fin 64) :
    0 < 1+order ∧ 1+order < 257+failures+32*b.val ∧
    257+failures+32*b.val < 321+pref ∧ 321+pref < 577+history ∧
    577+history < 833+order%16*64+last.val ∧ 833+order%16*64+last.val < 2048 := by
  omega

theorem expertCount : 1+2*4*5=41 := by decide

end ExpertLayer

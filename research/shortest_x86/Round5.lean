import Std

namespace Conditional

-- Each additional context bank owns a disjoint interval of the weight array.
theorem slot (a b x y : Nat) (hx : x < a) (hy : y < b) :
    x*b+y < a*b := by
  have h := Nat.mul_le_mul_right b hx
  rw [Nat.succ_mul] at h
  omega

theorem ranges (pref ord file history fails votes conf : Nat)
    (hp : pref < 256) (hv : votes < 256) (hc : conf < 32) :
    let ids := [2048+pref*8+ord%8,4096+pref*16+file%16,
                8192+pref*8+fails%8,10240+history%1024,
                11264+votes,11520+conf*8+ord%8,
                11776+conf*32+fails%32,12800+conf*8+file%8,
                13056+history%32*16+ord%16,13568+fails%1024,
                14592+(history/256)%256,14848+history%128*8+fails%8]
    List.Pairwise (· < ·) ids ∧ ∀ v ∈ ids, 2048 ≤ v ∧ v < 16384 := by
  dsimp
  constructor
  · simp
    repeat' apply And.intro
    all_goals omega
  · intro v h
    simp at h
    omega

theorem confidence (p : Nat) (h : p < 4096) :
    (if p ≥ 2048 then 4095-p else p)/64 < 32 := by split <;> omega

theorem family : 1+5*2*4=41 := by decide

end Conditional

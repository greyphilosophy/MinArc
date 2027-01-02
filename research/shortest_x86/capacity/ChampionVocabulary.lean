import Std
namespace MinArc.ChampionVocabulary

-- The leading sentinel distinguishes all partial bytes. At depth d,
-- 0 ≤ d ≤ 7, only a matching prefix may change the neural logit.
def nodeAt (byte depth : Nat) := (256+byte) / 2^(8-depth)
def bitAt (byte depth : Nat) := (256+byte) / 2^(7-depth) % 2

theorem nextPrefix (b d : Nat) (h : d < 8) :
    nodeAt b (d+1) = 2 * nodeAt b d + bitAt b d := by
  unfold nodeAt bitAt
  rw [show 8-(d+1) = 7-d by omega, show 8-d = 7-d+1 by omega,
      Nat.pow_succ, ← Nat.div_div_eq_div_mul]
  omega

theorem complete (b : Nat) : nodeAt b 8 = 256+b := by
  simp [nodeAt]

def quarterBias (tagMatch : Bool) (node byte depth level : Nat) : Int :=
  if tagMatch && node == nodeAt byte depth then
    if bitAt byte depth = 1 then level else -(level : Int)
  else 0

theorem gated (m : Bool) (node b d l : Nat) (h : node ≠ nodeAt b d) :
    quarterBias m node b d l = 0 := by simp [quarterBias,h]

theorem bounded (m : Bool) (node b d l : Nat) (h : l ≤ 7) :
    -7 ≤ quarterBias m node b d l ∧ quarterBias m node b d l ≤ 7 := by
  unfold quarterBias
  repeat' first | split | omega

-- Ring hash recurrence in unsigned 32-bit arithmetic. The oldest byte's
-- contribution cancels modulo 2^32, even when multiplication wraps.
theorem slide (old tail incoming power : UInt32) :
    (old*power + tail)*257 + incoming - old*(power*257)
      = tail*257 + incoming := by
  rw [UInt32.add_mul, UInt32.mul_assoc, UInt32.add_assoc]
  rw [UInt32.add_comm (old * (power * 257)), UInt32.add_sub_cancel]

-- Extra packed bytes include changes in the compressibility of the reader.
theorem breakEven (main packed : Nat) :
    main + packed + 61369 < 569117 ↔ main + packed < 507748 := by omega
end MinArc.ChampionVocabulary

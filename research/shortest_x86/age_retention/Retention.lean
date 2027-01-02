import Std
namespace MinArc.AgeRetention

-- Common-scale probability masses. Compare the ideal ratios by clearing
-- the two positive denominators. Equal scores evict the primary slot.
def evictAlt (p age q otherAge : Nat) : Prop := q * age < p * otherAge

theorem equalAge (p q a : Nat) (h : 0 < a) :
    evictAlt p a q a ↔ q < p := by
  exact Nat.mul_lt_mul_right h

theorem stale (p a b : Nat) (hp : 0 < p) (h : a < b) :
    evictAlt p a p b := Nat.mul_lt_mul_of_pos_left h hp

theorem monotone (p a q b c : Nat) (h : evictAlt p a q b) (later : b ≤ c) :
    evictAlt p a q c :=
  Nat.lt_of_lt_of_le h (Nat.mul_le_mul_left p later)

-- At insertion the word clock already advanced. Even one tick per neural
-- byte fits in the exact-integer range of binary32 and signed int32.
theorem ageDomain (stamp clock : Nat) (seen : stamp < clock)
    (bound : clock ≤ 18022496 / 8) :
    0 < clock-stamp ∧ clock-stamp < 2^24 ∧ clock-stamp < 2^31 ∧
    (UInt32.ofNat (clock-stamp)).toNat = clock-stamp := by
  rw [UInt32.toNat_ofNat', Nat.mod_eq_of_lt (by omega)]
  omega

-- The rounded reader need only use the same conversion on equal integer
-- inputs. No assertion that rounding preserves exact real-ratio order.
theorem signedScore {F : Type} (convert : Int → F) (divide : F → F → F)
    (p : F) (a : Nat) (small : a < 2^31) :
    divide p (convert (Int.ofNat a)) =
    divide p (convert (UInt32.ofNat a).toInt32.toInt) := by
  have eq : (UInt32.ofNat a).toInt32.toInt = Int.ofNat a := by
    exact Int32.toInt_ofNat_of_lt small
  rw [eq]

theorem net (stream packed saved added : Nat) (ok : saved ≤ stream) :
    stream-saved + (packed+added) + 61369 < stream+packed+61369 ↔
    added < saved := by omega
end MinArc.AgeRetention

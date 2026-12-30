import Std

namespace PrefixSpace

-- Unrestricted binary descriptions are partitioned by the next byte.
-- An interval may stop at the prefix itself.
def below (p : List UInt8) (budget : Nat) (x : List UInt8) :=
  x.length ≤ budget ∧ ∃ tail, x = p ++ tail

theorem expand (p : List UInt8) (b : Nat) (x : List UInt8) :
    below p b x ↔ (x = p ∧ p.length ≤ b) ∨ ∃ c, below (p ++ [c]) b x := by
  constructor
  · rintro ⟨h,t,rfl⟩
    cases t with
    | nil => simp at h; exact Or.inl ⟨by simp,h⟩
    | cons c cs => exact Or.inr ⟨c,h,cs,by simp⟩
  · rintro (⟨rfl,h⟩ | ⟨c,h,t,rfl⟩)
    · exact ⟨h,[],by simp⟩
    · exact ⟨h,c::t,by simp⟩

-- Necessary prefix for the selected standalone Linux ELF64 format.
def header : List UInt8 := [127,69,76,70,2,1,1]

theorem impossible (p : List UInt8) (b : Nat) (x : List UInt8)
    (h : below p b x) (e : below header b x)
    (small : p.length ≤ header.length) : header.take p.length = p := by
  obtain ⟨_,u,hu⟩ := h
  obtain ⟨_,v,hv⟩ := e
  have t := congrArg (List.take p.length) hu
  rw [hv, List.take_append_of_le_length small] at t
  simpa using t

-- A more expensive representative can be dropped for every remaining
-- budget only when the time bound is preserved as well.
theorem pareto (s t bytes cost addB addT B T : Nat)
    (hb : s ≤ bytes) (ht : t ≤ cost)
    (valid : bytes + addB ≤ B ∧ cost + addT ≤ T) :
    s + addB ≤ B ∧ t + addT ≤ T := by omega

end PrefixSpace

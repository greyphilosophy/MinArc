import Std

namespace DiscoveryRange

-- Renormalization is affine. Each introduced bit may be chosen freely
-- provided the resulting code stays in the post-renormalization interval.
theorem shift (l h x base bit : Int) (hb : bit = 0 ∨ bit = 1) :
    (l ≤ x ∧ x ≤ h) ↔
    (2*(l-base) ≤ 2*(x-base)+bit ∧ 2*(x-base)+bit ≤ 2*(h-base)+1) := by
  omega

theorem forced (code witness highWord : Nat)
    (alignment : witness = highWord * 4294967296 + 7694)
    (legal : witness + 1898129622 ≤ code + 2147491342 ∧
             code + 2147491342 ≤ witness + 3606000423) :
    code / 4294967296 = highWord ∨ code / 4294967296 + 1 = highWord := by omega

theorem finalByte (b : Int) :
    let v := 2147491342 + (b-128)*268435456
    (1898129622 ≤ v ∧ v ≤ 3606000423) ↔ (128 ≤ b ∧ b ≤ 133) := by
  dsimp
  omega

-- Prefix overlap for the four closest shorter packet boundaries.
abbrev overlap (j : Nat) :=
  (0x8567a480 % 256^(4-j)) / 16 = (0x0001e0ea / 256^j) / 16 ∨
  (0x8567a470 % 256^(4-j)) / 16 = (0x0001e0ea / 256^j) / 16

theorem closeMiss : ∀ j : Fin 4, ¬overlap j.val := by decide

theorem minimum (possible : Nat → Prop)
    (scan : ∀ m, m < 497148 → ¬possible m)
    (boundary : ∀ j : Fin 4, possible (497148+j.val) → overlap j.val)
    (witness : possible 497152) :
    possible 497152 ∧ ∀ m, possible m → 497152 ≤ m := by
  refine ⟨witness, ?_⟩
  intro m h
  by_cases early : m < 497148
  · exact False.elim (scan m early h)
  by_cases fit : 497152 ≤ m
  · exact fit
  let j : Fin 4 := ⟨m-497148, by omega⟩
  have hj : 497148 + j.val = m := by simp [j]; omega
  exact False.elim (closeMiss j (boundary j (hj.symm ▸ h)))

end DiscoveryRange

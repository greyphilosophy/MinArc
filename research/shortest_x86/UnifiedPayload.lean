import Std

namespace UnifiedPayload

-- A renormalization shifts the restricted code point left and consumes
-- exactly one bit. This includes the middle-half underflow case.
theorem shift (l h x base bit : Int) (hb : bit = 0 ∨ bit = 1) :
    (l ≤ x ∧ x ≤ h) ↔
    (2*(l-base) ≤ 2*(x-base)+bit ∧ 2*(x-base)+bit ≤ 2*(h-base)+1) := by
  omega

-- For a fixed branch history the renormalization bases are independent
-- of the actual code. The offset to the full input integer is affine.
theorem offset (input reg bias base bit : Int) (e : input = reg+bias) :
    input*2+bit = (2*(reg-base)+bit) + 2*(bias+base) := by omega

theorem decision (lo hi cut x : Int) (h : lo ≤ x ∧ x ≤ hi) :
    ((x ≤ cut) ↔ (lo ≤ x ∧ x ≤ cut)) ∧
    ((cut < x) ↔ (cut+1 ≤ x ∧ x ≤ hi)) := by omega

-- The observed full code minus the final register fixes this bias.
-- Every accepted alternative has the same leading T-32 bits when the
-- endpoint interval lies within a single 32-bit block.
theorem forcedPrefix (code witness highWord reg : Nat)
    (eqw : witness = highWord*4294967296 + reg)
    (bounds : code + reg ≥ witness + 584089589 ∧
              code + reg ≤ witness + 2356186233) :
    code / 4294967296 = highWord := by omega

-- Earlier boundaries inside the forced prefix must agree with the
-- observed first 32 side bits (or all remaining prefix bits).
theorem noShorter (n : Nat) (possible matchPrefix : Nat → Prop)
    (sound : ∀ m, m < n → possible m → matchPrefix m)
    (miss : ∀ m, m < n → ¬ matchPrefix m) (w : possible n) :
    possible n ∧ ∀ m, possible m → n ≤ m := by
  refine ⟨w, fun m hm => ?_⟩
  apply Nat.le_of_not_lt
  intro h
  exact miss m (by omega) (sound m (by omega) hm)

-- The final byte is followed by 27 fixed bits. A byte displacement
-- therefore contributes exactly 2^27 times that displacement.
theorem finalByte (b : Int) :
    let v := 1073745671 + (b-200)*134217728
    (584089589 ≤ v ∧ v ≤ 2356186233) ↔ (197 ≤ b ∧ b ≤ 209) := by
  dsimp
  omega

-- Side begins 00 01 e0 ea. The four close alignments have 27, 19,
-- 11 and 3 forced bits left, respectively. Derive all four misses
-- from the known short suffix 59 a3 10 1f c8 and side head.
abbrev partialMatch (offset : Nat) :=
  ((0xa3101fc8 % 256^(4-offset)) / 32) =
    ((0x0001e0ea / 256^offset) / 32)

theorem closeMiss : ∀ j : Fin 4, ¬partialMatch j.val := by decide

theorem calgaryMinimum (possible : Nat → Prop)
    (early : ∀ m, m < 497186 → ¬possible m)
    (close : ∀ j : Fin 4, possible (497186+j.val) → partialMatch j.val)
    (w : possible 497190) :
    possible 497190 ∧ ∀ m, possible m → 497190 ≤ m := by
  apply noShorter 497190 possible (fun _ => False) _ (by simp) w
  intro m hm hp
  by_cases h : m < 497186
  · exact early m h hp
  · let j : Fin 4 := ⟨m-497186, by omega⟩
    have hj : 497186 + j.val = m := by simp [j]; omega
    exact closeMiss j (close j (hj.symm ▸ hp))

end UnifiedPayload

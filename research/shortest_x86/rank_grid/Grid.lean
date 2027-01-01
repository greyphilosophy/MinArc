import Std
/-! Calgary repeat ranks only, split at 128 and 1152. The ten measured
lengths per tier use 12 through 16 coding bits with truncation, then
nearest rounding. Training stays at 12 bits. The packet includes a 20-byte
header and 62845 tag bytes. This certificate assumes independent streams
and supplied lengths. It excludes the decoder and all other Calgary lanes. -/
namespace MinArc.RankGrid

-- Independent state and fixed framing allow separate minima.
theorem keepLegacy (old candidate : Nat) : min old candidate ≤ old :=
  Nat.min_le_left _ _

def hot := [169571,169571,169569,169570,169569,169571,169568,169570,169570,169569]
def warm := [115153,115154,115154,115155,115155,115155,115155,115155,115155,115155]
def cold := [85608,85607,85607,85607,85607,85608,85607,85607,85607,85607]
def packet (h w c : Nat) := 20 + 62845 + h + w + c

theorem measured :
    (∃ h ∈ hot, ∃ w ∈ warm, ∃ c ∈ cold, packet h w c = 433193) ∧
    (∀ h ∈ hot, ∀ w ∈ warm, ∀ c ∈ cold, 433193 ≤ packet h w c) ∧
    packet 169571 115153 85608 = 433193 + 4 := by
  refine ⟨⟨169568, by decide, 115153, by decide, 85607, by decide, rfl⟩, ?_, rfl⟩
  intro h hh w hw c hc
  have a : ∀ x ∈ hot, 169568 ≤ x := by decide
  have b : ∀ x ∈ warm, 115153 ≤ x := by decide
  have d : ∀ x ∈ cold, 85607 ≤ x := by decide
  specialize a h hh
  specialize b w hw
  specialize d c hc
  unfold packet
  omega

-- Once 433193 is attained, such branches cannot tie or improve it.
theorem prune (h w c : Nat) (hw : 115153 ≤ w) (hc : 85607 ≤ c)
    (over : 169569 ≤ h) : 433194 ≤ packet h w c := by
  unfold packet
  omega
end MinArc.RankGrid

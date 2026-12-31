import Std
namespace Bands

-- A nonnegative column counts characters since the last decoded newline.
def band (col : Nat) := min 100 (col+2) / 6

theorem interval (col j : Nat) (h : j<16) :
    band col=j ↔ 6*j≤col+2 ∧ col+2<6*(j+1) := by
  unfold band
  omega

theorem saturated (col : Nat) : band col=16 ↔ 94≤col := by
  unfold band
  omega

theorem sequential (col : Nat) : min 100 (col+2) / 3 / 2 = band col := by
  unfold band
  omega

def advance (c : Nat) (br : Bool) := if br then 0 else c+1

theorem reset (start : Nat) (before after : List Bool) :
    (before ++ true :: after).foldl advance start = after.foldl advance 0 := by
  simp [List.foldl_append, advance]

end Bands

namespace Bands
def prices : List Nat := [571610,571587,571590,571585]
theorem least : 571585 ∈ prices ∧ ∀ x ∈ prices, 571585 ≤ x := by
  simp [prices]
end Bands

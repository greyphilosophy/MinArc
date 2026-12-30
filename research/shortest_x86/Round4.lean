import Std

namespace Patch

-- Every activated pixel reserves one slot. Slot zero is the sentinel.
theorem capacity (used i : Nat) (h : used ≤ i) (hi : i < 513216*8) :
    0 < used+1 ∧ used+1 < 4105729 := by omega

-- The head is updated after prediction. All previous links are strictly
-- older, so every traversal is causal even without the search cap.
def Older (link : Nat → Nat) := ∀ k, 0 < k → link k < k

def follow (link : Nat → Nat) (head : Nat) : Nat → Nat
  | 0 => head
  | n+1 => let p := follow link head n; if p=0 then 0 else link p

theorem past (link : Nat → Nat) (h : Older link) (head current n : Nat)
    (hh : head < current) : follow link head n < current := by
  induction n with
  | zero => exact hh
  | succ n ih =>
    simp only [follow]
    split
    · omega
    · exact Nat.lt_trans (h _ (by omega)) ih

-- At most 2048 weighted votes with 17 fractional bits fit a u32.
theorem accumulator (count : Nat) (h : count ≤ 2048) : 1+count*131072 < 2^32 := by
  omega

theorem lag (row : Nat) (h : row ≥ 1) : 0 < row*1728-8 := by omega

theorem family : 1+3*2*2=13 := by decide

end Patch

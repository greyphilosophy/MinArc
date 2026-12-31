import proofs.Primitives

namespace MinArc.Guild.Bytes

def gray (x : UInt8) := x ^^^ (x >>> 1)
def ungray (x : UInt8) :=
  x ^^^ (x >>> 1) ^^^ (x >>> 2) ^^^ (x >>> 3) ^^^
  (x >>> 4) ^^^ (x >>> 5) ^^^ (x >>> 6) ^^^ (x >>> 7)
def fold (x : UInt8) := x ^^^ (x >>> 2)
def unfoldTwo (x : UInt8) := x ^^^ (x >>> 2) ^^^ (x >>> 4) ^^^ (x >>> 6)
def halfTurn (x : UInt8) := x ^^^ 128
def rotateR (x : UInt8) := (x >>> 1) ||| (x <<< 7)
def rotateL (x : UInt8) := (x <<< 1) ||| (x >>> 7)
def swapPairs (x : UInt8) := ((x &&& 51) <<< 2) ||| ((x &&& 204) >>> 2)

theorem gray_inverse (x : UInt8) : ungray (gray x) = x ∧ gray (ungray x) = x := by
  unfold gray ungray
  bv_decide

theorem gray_pair (x : UInt8) : gray (gray x) = fold x := by
  unfold gray fold
  bv_decide

theorem ungray_pair (x : UInt8) : ungray (ungray x) = unfoldTwo x := by
  unfold ungray unfoldTwo
  bv_decide

theorem fold_inverse (x : UInt8) : unfoldTwo (fold x) = x ∧ fold (unfoldTwo x) = x := by
  unfold fold unfoldTwo
  bv_decide

theorem fold_three (x : UInt8) : fold (fold (fold x)) = unfoldTwo x := by
  unfold fold unfoldTwo
  bv_decide

theorem gray_four (x : UInt8) :
    gray (gray (gray (gray x))) = unfoldTwo (unfoldTwo x) := by
  unfold gray unfoldTwo
  bv_decide

theorem ungray_four (x : UInt8) :
    ungray (ungray (ungray (ungray x))) = unfoldTwo (unfoldTwo x) := by
  rw [ungray_pair (ungray (ungray x)), ungray_pair]

theorem permutations (x : UInt8) :
    halfTurn (halfTurn x) = x ∧ swapPairs (swapPairs x) = x ∧
    rotateL (rotateR x) = x ∧ rotateR (rotateL x) = x ∧
    x + 1 - 1 = x ∧ x - 1 + 1 = x := by
  unfold halfTurn swapPairs rotateL rotateR
  bv_decide

open MinArc.V1

theorem v1_gray (x : Bytes) (stack : List Bytes) :
    step 11 (x, stack) = some (x.map gray, stack) := rfl

theorem v1_fold (x : Bytes) (stack : List Bytes) :
    (step 11 (x, stack)).bind (step 11) = some (x.map fold, stack) := by
  change some ((x.map gray).map gray, stack) = _
  have h : gray ∘ gray = fold := funext gray_pair
  rw [List.map_map, h]

-- Table fusion can remove intermediate passes. Price the fused tables separately.
theorem fusion (f g : UInt8 → UInt8) (xs : Bytes) :
    (xs.map f).map g = xs.map (g ∘ f) := List.map_map

theorem fused_inverse (f g undoF undoG : UInt8 → UInt8)
    (hf : ∀ x, undoF (f x) = x) (hg : ∀ x, undoG (g x) = x) (xs : Bytes) :
    (xs.map (g ∘ f)).map (undoF ∘ undoG) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp only [List.map_cons, Function.comp_apply, hg, hf, ih]

theorem zigzag (x : UInt8) :
    let z := (x <<< 1) ^^^ ((0 : UInt8) - (x >>> 7))
    (z >>> 1) ^^^ ((0 : UInt8) - (z &&& 1)) = x := by
  bv_decide

end MinArc.Guild.Bytes

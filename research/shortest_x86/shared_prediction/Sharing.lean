import Std
namespace MinArc.SharedPrediction

-- Narrowing the vocabulary retains ID order and hence floating-point sum order.
theorem prefixRefinement (ids : List Nat) (prior next : Nat → Bool) :
    (ids.filter prior).filter next = ids.filter (fun i => prior i && next i) := by
  induction ids with
  | nil => rfl
  | cons a xs ih =>
    cases hp : prior a <;> cases hn : next a <;> simp [hp, hn, ih]

-- The scan keeps the first endpoint even if several IDs match.
def endpoint (ends : Nat → Bool) : List Nat → Option Nat → Option Nat
  | [], hit => hit
  | j :: js, hit => endpoint ends js (if hit.isSome then hit else if ends j then some j else none)

theorem keepFirst (ends : Nat → Bool) (ids : List Nat) (i : Nat) :
    endpoint ends ids (some i) = some i := by
  induction ids with
  | nil => rfl
  | cons _ _ ih => exact ih

theorem reuseEndpoint (ends : Nat → Bool) (ids : List Nat) :
    endpoint ends ids none = ids.find? ends := by
  induction ids with
  | nil => rfl
  | cons a xs ih =>
    cases h : ends a <;> simp [endpoint, List.find?, h, keepFirst, ih]

-- Cache the index, never the mutable age bonus. Equal tags address the
-- same value even if earlier gradient updates have modified that value.
theorem reuseAge (tag : Nat → Nat → Nat → Nat) (clock stamp uses : Nat)
    (cached : Nat) (saved : cached = tag clock stamp uses) (updated : Nat → Int) :
    updated cached = updated (tag clock stamp uses) := by rw [saved]

-- Each block of 48 is a cross of 16 masks and three lexical passes.
def packed : List Nat := [14768, 14751, 14804, 14794, 14770, 14829, 14759, 14750, 14798, 14772, 14756, 14805, 14759, 14753, 14795, 14779, 14773, 14814, 14743, 14748, 14781, 14772, 14766, 14805, 14780, 14759, 14804, 14813, 14772, 14840, 14759, 14728, 14787, 14785, 14763, 14809, 14781, 14753, 14806, 14783, 14770, 14807, 14748, 14728, 14776, 14768, 14766, 14792, 14832, 14837, 14869, 14878, 14833, 14904, 14835, 14812, 14868, 14875, 14846, 14906, 14831, 14822, 14867, 14853, 14840, 14888, 14835, 14810, 14869, 14847, 14848, 14882, 14854, 14844, 14877, 14881, 14849, 14904, 14830, 14830, 14856, 14850, 14842, 14872, 14859, 14821, 14881, 14848, 14854, 14873, 14827, 14801, 14851, 14843, 14848, 14865]
def bestIndex : Nat := 91
def bestSize : Nat := 569084
def cost (i size : Nat) :=
  (if i < 48 then 493002 else 492914) + size + 37467 + 4573 + 18249 + 1080

def totals := (List.range 96).zipWith cost packed
set_option maxRecDepth 4096
set_option maxHeartbeats 800000
theorem coverage : packed.length = 96 ∧ totals.length = 96 := by decide
theorem winner : totals[bestIndex]? = some bestSize ∧
    totals.all (fun n => decide (bestSize ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : bestSize ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp winner.2 n h)
theorem saving : totals[48]? = some (bestSize + 31) := by decide
end MinArc.SharedPrediction

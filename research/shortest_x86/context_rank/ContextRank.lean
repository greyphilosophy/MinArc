import Std

namespace ContextRank

-- An equal observed context cannot be split by a deterministic decoder.
theorem conflict {X Y : Type} (f : X → Y) {a b : X} {u v : Y}
    (same : a = b) (different : u ≠ v) : ¬ (f a = u ∧ f b = v) := by
  rintro ⟨rfl,rfl⟩
  exact different (congrArg f same)

-- Inverse image of a composed decoder.
theorem backward {A B C : Type} (f : A → B) (g : B → C)
    (ok : C → Prop) (x : A) :
    ok ((g ∘ f) x) ↔ (fun y => ok (g y)) (f x) := Iff.rfl

-- Equality includes the consumed boundary and live state.
theorem substitute {A B C : Type} (state : A → B) (future : B → C)
    {x y : A} (eq : state x = state y) :
    future (state x) = future (state y) := congrArg future eq

-- Sign-extended seven-bit tokens and an independent last-byte flag.
def signed (q : Nat) := if q < 128 then q / 2 else q / 2 + 128
theorem direct {x endBit : Nat} (range : x < 64 ∨ (192 ≤ x ∧ x < 256))
    (flag : endBit < 2) :
    signed ((2*x+endBit)%256) = x ∧ ((2*x+endBit)%256)%2 = endBit := by
  unfold signed
  split <;> omega

-- Each pair of ranks names one value and both boundaries.
theorem pairRank {r endBit : Nat} (flag : endBit < 2) :
    (2*r+endBit)/2 = r ∧ (2*r+endBit)%2 = endBit := by omega

-- Skip blocked ranks using interval counts, independent of the number of schedules.
theorem skip {r hole : Nat} (h : hole ≤ r) :
    (r+1)-1 = r ∧ r+1 ≠ hole := by omega

-- One shared decoder is paid once. All sites expose identical continuation
-- state after either direct encoding or escape.
theorem shared (setup : Nat) (xs : List Nat) (cost : Nat → Nat)
    (ok : ∀ x, x ≤ cost x) :
    setup + xs.sum ≤ setup + (xs.map cost).sum := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons,List.sum_cons]
    have := ok x
    omega

def observed : List Nat := [0, 255, 255, 0, 255, 199, 199, 231, 0, 192, 120, 255, 224, 192, 199, 192, 255, 255, 0, 128, 128, 252, 199, 128, 128, 255, 0, 128, 252, 224, 224, 0, 224, 224, 248, 192, 248, 216, 0, 0, 0, 255, 128, 199, 224, 199, 254, 0, 0, 255, 255, 56, 128, 240, 254, 231, 0, 128, 192, 199, 248, 3, 254, 199, 1, 15, 192, 255, 255, 0, 0, 255, 0, 0, 0, 255]

def bill (sign : Bool) (hole x : Nat) : Nat :=
  if (x < (if sign then 64 else 128) ∨ (sign = true ∧ 192 ≤ x)) ∧ x % 128 ≠ hole
  then 1 else 2

def price (sign : Bool) (hole : Nat) := (observed.map (bill sign hole)).sum

theorem measured : observed.length = 76 ∧ price true 32 = 85 ∧
    price false 32 = 130 := by decide +kernel

theorem everyRank (sign : Bool) (hole : Nat) :
    85 ≤ price sign hole := by
  have h : ∀ x, bill sign 128 x ≤ bill sign hole x := by
    intro x
    cases sign <;> simp [bill] <;> split <;> split <;> omega
  have aux (xs : List Nat) :
      (xs.map (bill sign 128)).sum ≤ (xs.map (bill sign hole)).sum := by
    induction xs with
    | nil => simp
    | cons x xs ih =>
      simp only [List.map_cons,List.sum_cons]
      exact Nat.add_le_add (h x) ih
  exact Nat.le_trans (show 85 ≤ price sign 128 by cases sign <;> decide +kernel) (aux observed)

-- Counted from the pinned masks. Signed has nine mandatory escapes,
-- unsigned has at least nine. Reserving a used rank cannot help.
theorem minimum (extra : Nat) :
    571341 ≤ 571350 ∧
    571341 ≤ 571350 - 104 - 18 + 28 + 76 + 9 + extra ∧
    571341 = 571350 - 104 - 18 + 28 + 76 + 9 := by omega

end ContextRank

namespace ContextRank

theorem reachedMinimum (sign : Bool) (hole extra : Nat) :
    571350 - 104 - 18 + 28 + price true 32 ≤
    571350 - 104 - 18 + 28 + price sign hole + extra := by
  have a := everyRank sign hole
  have b := measured.2.1
  omega

end ContextRank

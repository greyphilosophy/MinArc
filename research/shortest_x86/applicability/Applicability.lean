import Init
namespace Applicability

-- The catalog persists independently of the order in which it is scheduled.
theorem retain (catalog new : List α) (x : α) (known : x ∈ catalog) :
    x ∈ catalog ++ new := List.mem_append_left new known

-- Learning keeps counts and signed gain, even on losses.
def update (old : Nat × Int) (gain : Int) := (old.1+1,old.2+gain)
theorem accumulate (s : Nat × Int) (x y : Int) :
    update (update s x) y = (s.1+2,s.2+(x+y)) := by
  simp [update, Int.add_assoc]

-- Exact exploration budget on the remaining queue, before parent closure.
theorem quota (rest : List α) (n : Nat) :
    (rest.take n).length = min n rest.length := by simp

theorem scheduled (rest : List α) (a : α) (n : Nat) (h : a ∈ rest) :
    a ∈ rest.take n ∨ a ∈ rest.drop n := by
  rw [← List.mem_append, List.take_append_drop]
  exact h

-- Positive complementary evidence is strictly better than both parents.
theorem synergy (a b joint : Nat) :
    0 < min a b - joint ↔ joint < a ∧ joint < b := by omega

-- Inverse of two byte differences, conditional on the recovered lag values.
theorem delta (x a : Nat) (hx : x < 256) (ha : a < 256) :
    ((x + 256 - a) % 256 + a) % 256 = x := by omega

theorem pair (f g f' g' : α → α)
    (hf : ∀ x, f' (f x) = x) (hg : ∀ x, g' (g x) = x) (x : α) :
    f' (g' (g (f x))) = x := by rw [hg,hf]

-- The classifier is absent from this test. Only a cost floor can exclude.
theorem exclude (floor incumbent payload : Nat) (h : incumbent ≤ floor) :
    incumbent ≤ floor + payload := by omega

def charge (reader blocks : Nat) := reader + 4 + 2*blocks

theorem applies (old reader blocks payload : Nat) :
    (charge reader blocks : Int) < (old : Int) - payload ↔
    charge reader blocks + payload < old := by omega

inductive Aligned (R : α → β → Prop) : List α → List β → Prop where
  | nil : Aligned R [] []
  | cons : R a b → Aligned R xs ys → Aligned R (a::xs) (b::ys)

-- A portable sufficient condition, if the supplied per-block caps hold.
theorem sufficient (old reader blocks : Nat) (actual caps : List Nat)
    (bound : Aligned (· ≤ ·) actual caps)
    (fits : charge reader blocks + caps.sum < old) :
    charge reader blocks + actual.sum < old := by
  have h : actual.sum ≤ caps.sum := by
    clear fits
    induction bound with
    | nil => exact Nat.le_refl _
    | cons le _ ih => simp only [List.sum_cons]; omega
  omega

-- Independent reset-fragment lengths add. Solid streams are priced separately.
theorem separable (rows : List (List Nat)) (picked other : List Nat)
    (least : Aligned (fun p row => ∀ x ∈ row, p ≤ x) picked rows)
    (valid : Aligned (fun x row => x ∈ row) other rows) :
    picked.sum ≤ other.sum := by
  induction least generalizing other with
  | nil => cases valid; exact Nat.le_refl _
  | cons h _ ih =>
    cases valid with
    | cons mem tail => exact Nat.add_le_add (h _ mem) (ih _ tail)

theorem fallback (old proposed : Nat) : min old proposed ≤ old := Nat.min_le_left _ _
end Applicability

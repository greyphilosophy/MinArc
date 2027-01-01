import Neural

namespace Rates
open Neural

-- A single coordinate covers each numerator from three to twelve.
abbrev Rate := Fin 10
abbrev Pair := Fin 9
def numerator (i : Rate) := i.val + 3
def settings (i : Rate) (p : Pair) :=
  [#[10,8,12][p.val%3]!, #[12,10,14][p.val/3]!, numerator i]

theorem range (r : Nat) : (∃ i, numerator i = r) ↔ 3 ≤ r ∧ r ≤ 12 := by
  constructor
  · rintro ⟨i,rfl⟩
    unfold numerator
    omega
  · intro h
    exact ⟨⟨r-3, by omega⟩, by simp [numerator]; omega⟩

-- The old grid stored numerators 4,3,5 in that order.
def oldKey (m : Model) : Rate × Pair :=
  (⟨#[1,0,2][m.val/9]! % 10, Nat.mod_lt _ (by decide)⟩, Fin.ofNat' 9 m.val)

theorem agrees : ∀ m, settings (oldKey m).1 (oldKey m).2 = gains m := by decide

def pairs := List.finRange 9
def rates := List.finRange 10
def fresh := rates.filter fun i => decide (5 < numerator i)
theorem fresh_iff (i : Rate) : i ∈ fresh ↔ 5 < numerator i := by
  have h : ∀ j : Rate, j ∈ rates := by decide
  simp [fresh,h i]

def changes (p w : Pair) := delta (p.val%3) (w.val%3) + delta (p.val/3) (w.val/3)
def queue (w : Pair) := pairs.mergeSort fun p q => changes p w ≤ changes q w
theorem required (w p : Pair) : p ∈ queue w := by
  have h : ∀ j : Pair, j ∈ pairs := by decide
  simp [queue,h p]

def plans := fresh.map fun i => pairs.map fun w => [settings i w, (queue w).map Fin.val]

abbrev Cost := Rate → Pair → Layout → Nat
def coversAt (bound : Cost) (i : Rate) (n : Nat) :=
  pairs.all fun p => layouts.all fun l => decide (n ≤ bound i p l)

theorem lower (bound cost : Cost) (i : Rate) (n : Nat)
    (sound : ∀ r p l, bound r p l ≤ cost r p l)
    (closed : coversAt bound i n = true) (p : Pair) (l : Layout) (expanded : Bool) :
    n ≤ cost i p l + (if expanded then 18 else 0) := by
  have h : ∀ j : Pair, j ∈ pairs := by decide
  have row := List.all_eq_true.mp closed p (h p)
  have low := of_decide_eq_true (List.all_eq_true.mp row l (coversLayout l))
  exact Nat.le_trans low (Nat.le_trans (sound i p l) (Nat.le_add_right _ _))

theorem minimum (bound cost : Cost) (w : Rate) (v : Pair) (u : Layout) (n : Nat)
    (sound : ∀ r p l, bound r p l ≤ cost r p l) (win : cost w v u = n)
    (closed : rates.all (fun i => coversAt bound i n) = true) :
    ∀ i p l e, cost w v u ≤ cost i p l + (if e = true then 18 else 0) := by
  intro i p l e
  rw [win]
  have h : ∀ j : Rate, j ∈ rates := by decide
  exact lower bound cost i n sound (List.all_eq_true.mp closed i (h i)) p l e

-- A strict win must beat each previous per-rate budget including the reader.
theorem budget (main sent remaining incumbent : Nat)
    (cut : incumbent ≤ fixed + main + sent) :
    incumbent ≤ fixed + main + (sent + remaining) := cap _ _ _ _ cut

end Rates

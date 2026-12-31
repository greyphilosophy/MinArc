import Init

namespace Predictive

-- C++ truncates signed division toward zero. The sign (including the
-- confidence fold) selects addition or subtraction of this magnitude.
def magnitude (p s : Nat) := (p * (32767 - p) / 32768) * s / 128

theorem bounded (p s : Nat) (hp : p ≤ 32767) (hs : s ≤ 128) :
    magnitude p s ≤ p ∧ p + magnitude p s ≤ 32767 := by
  have h := Nat.mul_le_mul_left p (show 32767 - p ≤ 32768 by omega)
  have g := Nat.mul_le_mul_right (32767 - p) (show p ≤ 32768 by omega)
  have m := Nat.mul_le_mul_left (p * (32767 - p) / 32768) hs
  unfold magnitude
  omega

-- Each edge covers [a,b) with one allowed correction.
abbrev Gain := Nat → Nat → Int → Int
inductive Path (gain : Gain) (allowed : Int → Prop) : Nat → Nat → Int → Prop
  | empty : Path gain allowed 0 0 0
  | append {k a b v s} : Path gain allowed k a v → a < b → allowed s →
      Path gain allowed (k+1) b (v + gain a b s)

variable {gain : Gain} {allowed : Int → Prop} {k n v}
theorem reachable (h : Path gain allowed k n v) :
    k ≤ n ∧ (k = 0 → n = 0) := by
  induction h with
  | empty => simp
  | append => omega

-- Potentials need only cover reachable predecessors inside the finite grid.
structure Bound (gain : Gain) (allowed : Int → Prop) (depth bins : Nat)
    (table : Nat → Nat → Int) : Prop where
  root : table 0 0 = 0
  edge : ∀ i a b s, i < depth → b ≤ bins → i ≤ a → (i = 0 → a = 0) →
    a < b → allowed s → table i a + gain a b s ≤ table (i+1) b

theorem upper {depth bins table} (cert : Bound gain allowed depth bins table)
    (h : Path gain allowed k n v) (hk : k ≤ depth) (hn : n ≤ bins) :
    v ≤ table k n := by
  induction h with
  | empty => simp [cert.root]
  | @append i a b w s prev lt ok ih =>
    have r := reachable prev
    have prevBound := ih (by omega) (by omega)
    exact Int.le_trans (show w + gain a b s ≤ table i a + gain a b s by omega)
      (cert.edge i a b s (by omega) hn r.1 r.2 lt ok)

theorem optimal {table} (cert : Bound gain allowed k n table)
    (hit : Path gain allowed k n (table k n)) :
    ∃ best, Path gain allowed k n best ∧ ∀ x, Path gain allowed k n x → x ≤ best :=
  ⟨_, hit, fun _ h => upper cert h (Nat.le_refl _) (Nat.le_refl _)⟩

-- The fixed spans cancel. A better stream alone need not win.
theorem cheaper (fixed base code stream packed : Nat) :
    fixed + stream + packed < fixed + base + code ↔
      (base : Int) - stream > (packed : Int) - code := by omega

end Predictive

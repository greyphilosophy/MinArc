import Std

namespace CalgarySplit

structure FilePrice where
  name : String
  emitted : Nat
  side : Nat
  restarted : Nat
  cold : Nat
  lookahead : Nat
  header : Nat
  reader : Nat
  references : List Nat
  deriving Repr, DecidableEq

def joint (x : FilePrice) := x.emitted + x.side
def standalone (x : FilePrice) := x.cold + x.lookahead + x.header + x.reader
def best (x : FilePrice) := x.references.foldl min (x.references.headD 0)
def gap (x : FilePrice) : Int := (joint x : Int) - best x

theorem fold_best (xs : List Nat) (a : Nat) :
    (xs.foldl min a = a ∨ xs.foldl min a ∈ xs) ∧
    xs.foldl min a ≤ a ∧ ∀ b ∈ xs, xs.foldl min a ≤ b := by
  induction xs generalizing a with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨h, hl, hr⟩ := ih (min a x)
    simp only [List.foldl_cons, List.mem_cons]
    refine ⟨?_, by omega, ?_⟩
    · rcases h with h | h
      · by_cases ha : a ≤ x
        · left; omega
        · right; left; omega
      · exact Or.inr (Or.inr h)
    · intro b hb
      rcases hb with hb | hb
      · omega
      · exact hr b hb

theorem attained (x : FilePrice) (h : x.references ≠ []) :
    best x ∈ x.references ∧ ∀ b ∈ x.references, best x ≤ b := by
  unfold best
  obtain ⟨ha, _, hb⟩ := fold_best x.references (x.references.headD 0)
  refine ⟨?_, hb⟩
  rcases ha with ha | ha
  · rw [ha]
    cases he : x.references with
    | nil => contradiction
    | cons => simp
  · exact ha

-- Keep the signs even when a file improves or cross-file learning hurts.
theorem isolate (x : FilePrice) :
    (standalone x : Int) - joint x =
      ((x.cold : Int) - x.restarted) + ((x.restarted : Int) - x.emitted)
      + ((x.header : Int) + x.lookahead - x.side) + x.reader := by
  unfold standalone joint
  omega

theorem total_gap (xs : List FilePrice) (shared theirs : Nat) :
    ((xs.map joint).sum : Int) + shared - ((xs.map best).sum + (theirs : Int)) =
    (xs.map gap).sum + shared - theirs := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons, gap] at *
    omega

theorem accept (base candidate extra : Nat) :
    min base (candidate + extra) ≤ base := Nat.min_le_left _ _

theorem profitable (x : FilePrice) (extra : Nat) :
    best x + extra < joint x ↔ (extra : Int) < gap x := by
  unfold gap
  omega

end CalgarySplit

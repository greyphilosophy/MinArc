import Std

namespace MinArc.Activation

-- Each cell fixes the earlier mistake history AND a decoder-visible
-- activation bin. Entries are lower/upper charges in common fixed-point
-- bit units for a predeclared correction menu on the same decisions.
structure Charge where
  lo : Nat
  hi : Nat
  ordered : lo ≤ hi

-- A nonempty menu includes the unchanged neural forecast.
structure Cell where
  base : Charge
  alternatives : List Charge

def floorCost (c : Cell) : Nat :=
  c.alternatives.foldr (fun q acc => min q.lo acc) c.base.lo

private theorem lower (b : Nat) (xs : List Charge) (x : Charge)
    (hx : x.lo = b ∨ x ∈ xs) :
    xs.foldr (fun q acc => min q.lo acc) b ≤ x.lo := by
  induction xs with
  | nil => simp at hx; simp [hx]
  | cons a xs ih =>
    simp only [List.foldr_cons]
    rcases hx with h | h
    · exact Nat.le_trans (Nat.min_le_right _ _) (ih (.inl h))
    · rcases List.mem_cons.mp h with h | h
      · subst x
        exact Nat.min_le_left _ _
      · exact Nat.le_trans (Nat.min_le_right _ _) (ih (.inr h))

-- Choose one menu entry per cell, never per bit.
inductive Prices : List Cell → Nat → Prop
  | empty : Prices [] 0
  | step {c : Cell} {cs : List Cell} {x : Charge} {p rest : Nat}
      (allowed : x = c.base ∨ x ∈ c.alternatives)
      (bounds : x.lo ≤ p ∧ p ≤ x.hi) (tail : Prices cs rest) :
      Prices (c :: cs) (p + rest)

theorem oracle {cs : List Cell} {p : Nat} (h : Prices cs p) :
    (cs.map floorCost).sum ≤ p := by
  induction h with
  | empty => simp
  | @step c cs x p rest allowed bounds tail ih =>
    simp only [List.map_cons, List.sum_cons]
    apply Nat.add_le_add _ ih
    apply Nat.le_trans _ bounds.1
    apply lower
    exact allowed.imp (fun e => congrArg Charge.lo e) id

-- The candidate main stream cannot beat the optimistic charge by more
-- than slack (including interval rounding and termination). All costs
-- must share units. Equality is insufficient for a strict win.
theorem reject {cs : List Cell} {p : Nat} (h : Prices cs p)
    (main overhead slack incumbent : Nat)
    (coder : p ≤ main + slack)
    (test : incumbent + slack ≤ (cs.map floorCost).sum + overhead) :
    incumbent ≤ main + overhead := by
  have := oracle h
  omega

-- A fixed causal policy needs an upper bound, not the hindsight oracle.
theorem pays (upper main overhead slack incumbent : Nat)
    (coder : main ≤ upper + slack)
    (test : upper + slack + overhead < incumbent) :
    main + overhead < incumbent := by omega

-- In one history, compare the charges of two corrections across two
-- activation bins. A split helps over both pooled choices exactly when
-- each local preference covers the whole incremental routing cost.
theorem split (aa ab ba bb fee : Nat) :
    aa + bb + fee < min (aa + ba) (ab + bb) ↔
      aa + fee < ab ∧ bb + fee < ba := by omega

-- A pilot predicts four charges on the target horizon. Each charge may
-- drift by at most radius in either direction. Only the adverse directions
-- are needed. The pooling comparator may choose either correction.
structure Table where
  aa : Nat
  ab : Nat
  ba : Nat
  bb : Nat

def Table.pooled (t : Table) := min (t.aa + t.ba) (t.ab + t.bb)
def Table.routed (t : Table) := t.aa + t.bb

def Table.signal (t : Table) : Nat :=
  min (t.ab - t.aa) (t.ba - t.bb)

theorem signalExact (t : Table) (fee : Nat) :
    t.routed + fee < t.pooled ↔ fee < t.signal := by
  unfold Table.routed Table.pooled Table.signal
  omega

theorem forecast (pilot target : Table) (radius fee : Nat)
    (a : target.aa ≤ pilot.aa + radius)
    (b : pilot.ab ≤ target.ab + radius)
    (c : pilot.ba ≤ target.ba + radius)
    (d : target.bb ≤ pilot.bb + radius)
    (screen : fee + 2 * radius < pilot.signal) :
    target.routed + fee < target.pooled := by
  rw [signalExact]
  unfold Table.signal at *
  omega

-- Compute the affordable extra whole bytes after reserving uncertainty.
-- Strict inequality avoids treating a tie as a saving.
def affordable (t : Table) (radius ticksPerByte bytes : Nat) : Bool :=
  decide (bytes * ticksPerByte + 2 * radius < t.signal)

theorem affordable_sound (pilot target : Table) (radius unit bytes : Nat)
    (a : target.aa ≤ pilot.aa + radius)
    (b : pilot.ab ≤ target.ab + radius)
    (c : pilot.ba ≤ target.ba + radius)
    (d : target.bb ≤ pilot.bb + radius)
    (screen : affordable pilot radius unit bytes = true) :
    target.routed + bytes * unit < target.pooled :=
  forecast pilot target radius _ a b c d (of_decide_eq_true screen)

-- Synthetic bits. Opposite preferences can cancel under pooling.
example : affordable ⟨20, 44, 44, 20⟩ 4 8 1 = true := by decide
example : affordable ⟨20, 44, 44, 20⟩ 4 8 2 = false := by decide
example : affordable ⟨20, 44, 20, 44⟩ 0 8 0 = false := by decide

-- A fixed policy supplies one preselected charge interval per cell.
-- Summing upper endpoints certifies its cost under the stated error bounds.
theorem fixedPolicy (chosen : List (Charge × Nat))
    (bounded : ∀ q ∈ chosen, q.2 ≤ q.1.hi) :
    (chosen.map Prod.snd).sum ≤ (chosen.map fun q => q.1.hi).sum := by
  induction chosen with
  | nil => simp
  | cons q qs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (bounded q (by simp))
      (ih (fun x hx => bounded x (by simp [hx])))

-- A synthetic rejection including one tick of coder slack.
example : ([Cell.mk ⟨40,42,by decide⟩ [⟨36,38,by decide⟩],
            Cell.mk ⟨30,30,by decide⟩ [⟨35,36,by decide⟩]].map floorCost).sum
            + 5 = 70 + 1 := by decide

end MinArc.Activation

import ChampionGates
open MinArc.ChampionGates

example : (stride 0, window 0) = (4,12) ∧
          (stride 40000, window 40000) = (20,40) := by decide
example : blend 4 1 (-4) 4 = 8 ∧ blend 4 3 (-4) 4 = -8 := by decide

private def old : MinArc.Twelve.Event := ⟨fun _ => 9, 0, fun _ => Nat.le_refl 9⟩
-- A new expert's harmful events add nothing to its optimistic improvement.
example : let xs : List Extra := [⟨old,3⟩,⟨old,20⟩,⟨old,9⟩]
          (xs.map gain).sum = 6 ∧ (xs.map expanded).sum = 21 := by decide
example : 2076699793626 + 14832 * 134217728 = 4067417135322 ∧
          2613973358810 + 14832 * 134217728 = 4604690700506 := by decide

#print axioms strictlyMoreMatrices
#print axioms stepMemory
#print axioms adaptiveWitness
example : epsteinWindow 0 = window 0 ∧ epsteinWindow 2500 = 15 ∧
    window 2500 = 12 := by decide

#print axioms epsteinWindowSafe
#print axioms matureSchedules
#print axioms windowSafe
#print axioms sameAuxiliary
#print axioms prefixCausal
#print axioms synchronized
#print axioms gainIdentity
#print axioms requiredNewSignal
#print axioms reject511
#print axioms reject507

import proofs.Joint
open MinArc.V1 MinArc.Joint
set_option maxRecDepth 8192

example (x y : Bytes) : PairOptimal x y (bestPair x y) := bestPair_spec x y
example : readPair [3,4,3,9,2,3,1] = some ([1,2,3], [1,2,3]) := by decide
example : readPair [4,0,1,2,3] = none := by decide
example : readPair [255] = none := by decide
example : readPair [0] = some ([],[]) := by decide
example : readPair [255,0,2,255,5] = some (List.replicate 255 5,[]) := by decide
example : readPair [255,1,1,5,2,255,5] = some (List.replicate 256 5,[]) := by decide
example : minLength [1,2,3] + minLength [1,2,3] = 8 := by decide

-- Setup costs 5, direct use costs 6, shared use costs 3.
def direct : Choice := ⟨6, []⟩
def shared : Choice := ⟨3, [0]⟩
def menu := [[direct,shared], [direct,shared]]
example : cost [5] [direct, direct] = 12 := by decide
example : cost [5] [shared, direct] = 14 := by decide
example : cost [5] [direct, shared] = 14 := by decide
example : cost [5] [shared, shared] = 11 := by decide
example : cost [5] (select [5] menu [direct,direct]) = 11 := by decide
example : cost [5,7] [⟨2,[0,0,1]⟩,⟨3,[1]⟩] = 17 := by decide
example : select [5] [[direct, ⟨0,[1]⟩]] [direct] = [direct] := by decide
example : select [3] [[direct, shared]] [direct] = [direct] := by decide
example : select [] [] [] = [] := by decide
example : plans [[]] = [] := by decide
example : ¬ ∃ w, readPair w = some ([],[]) ∧ w.length < minLength [] + minLength [] := by
  rw [break_even]
  decide
example : (bestPair [1,2,3] [1,2,3]).length ≤ 7 :=
  (sharing_wins 3 1 (by decide) (by decide) (by decide)).1

-- Both inputs are nonempty, but paying the cut consumes all potential gain.
example : ¬ ∃ w, readPair w = some ([1],[2,7]) ∧ w.length < minLength [1] + minLength [2,7] := by
  rw [break_even, header, if_pos (by decide)]
  decide

-- Prove 11 is the global minimum of this menu, not just one cheaper plan.
example : ∀ q, allowed [5] menu q → 11 ≤ cost [5] q := by
  have ok : allowed [5] menu [direct,direct] := by
    simp [allowed, menu, fitsMenu, valid, direct]
  have eq : cost [5] (select [5] menu [direct,direct]) = 11 := by decide
  rw [← eq]
  exact (select_optimal _ _ _ ok).2

import proofs.Bank
open MinArc.Bank
example : keep 4 [1,2,3,4,50] = [1,2,3,4] := by decide
example : keep 0 [3] = [] := by decide
example : update 0 1024 900 true = 124 := by decide
example : update (-33) 1024 900 false = -932 := by decide
example : cheapest 13 [19,8,11] = 8 := by decide
example : cheapest 9 [10,9,12] = 9 := by decide

-- Picking the shortest first packet is unsound if path choice changes state.
example : (1 : Nat) < 2 ∧ 1 + 10 > 2 + 1 := by decide
-- A bad intermediate correction must not prevent testing the following one.
example : cheapest 9 [12,7] = 7 := by decide
-- Retained observations cannot enforce a hard upper limit.
example : keep 4 [8,6,5,4,3] = [8,6,5,4] := by decide
example : push 4 25 (some 21) [5,3,1,9] = [4,5,3,1] := by decide
example : push 4 25 none [] = [] := by decide

def exampleBank : Bank Nat Nat :=
  ⟨fun s x => s+x, fun _ _ => 20, fun s x => if s=0 then [9,15] else [x,12]⟩
example : prices exampleBank 0 [3,7,8] = [9,7,8] := by decide

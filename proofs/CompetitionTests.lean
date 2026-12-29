import proofs.Competition
open MinArc.Competition MinArc.Knowledge MinArc.V1

-- Two individually losing alternatives, profitable together.
example : Quartet 100 101 102 99 := by decide +kernel
example : ¬ Quartet 100 101 102 100 := by decide +kernel
example : ¬ Quartet 100 99 102 90 := by decide +kernel

example : fixup [9,8] [8,10] = some [1,2] := by decide +kernel
example : fixup [9] [8,10] = none := by decide +kernel
example : fixup [9,8] [8] = none := by decide +kernel
example : fixup [] [] = some [] := by decide +kernel
example : ¬ Efficient ⟨0,0,10,0⟩ ⟨1,1,7,1⟩ := by decide +kernel
example : Efficient ⟨0,0,10,0⟩ ⟨1,1,6,1⟩ := by decide +kernel

-- Lower payload alone cannot establish a strict win.
example : ¬ Efficient ⟨0,0,10,0⟩ ⟨0,10,0,1⟩ := by decide +kernel

open MinArc.Joint MinArc.Optimize
-- Repeated IDs and distinct IDs with equal fees.
example : overlap [(5,0),(5,1)] ⟨3,[0,0]⟩ ⟨3,[0,1]⟩ = 5 := by decide +kernel
example : overlap [(5,0),(5,1)] ⟨3,[0]⟩ ⟨3,[1]⟩ = 0 := by decide +kernel
example : pay [(4,0)] [⟨4,[0]⟩,⟨4,[0]⟩] = 12 := by decide +kernel
example : pay [(5,0)] [⟨3,[0]⟩,⟨3,[0]⟩] < 12 := by decide +kernel
example : correct [9,8] [0,8,10] = some [1,2] := by decide +kernel
example : correct [9,8] [0,8] = none := by decide +kernel

-- Distinct predictions and targets, same error [1,2,3]. Includes split header.
example : repairPair [0,0,0] [7,7,7] [3,4,3,9,2,3,1] =
    some ([1,2,3], [6,5,4]) := by decide +kernel
example : repairPair [0,0,0] [7,7,7] [2,4,3,9,2,3,1] = none := by decide +kernel

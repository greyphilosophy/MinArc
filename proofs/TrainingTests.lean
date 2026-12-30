import proofs.Training
open MinArc.Training
example : half (-32768) = -16384 ∧ half (-3) = -1 := by decide
example : guard 8191 6 [-32768,32767,32] = [-4096,4095,4] := by decide
example : fire 0 65536 = false ∧ fire 0 65537 = true := by decide
example : advance 0 65537 = 4 ∧ advance 1 65537 = 0 := by decide
example : fire 4 16385 = true ∧ fire 0 16385 = false := by decide
#print axioms guardSafe
#print axioms partialSafe
#print axioms feedbackCriterion
#print axioms carry

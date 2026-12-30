import proofs.FinalFit
open MinArc.FinalFit
example : step true 1024 500 = 1280 ∧ step false 1024 (-512) = 768 := by decide
example : step false 2010 256 = 2048 ∧ step false 10 (-42) = 0 := by decide
example : prune false 8388608 261073984 = true := by decide
example : prune false 8388608 536870912 = false := by decide
example : prune true 8388608 999999999 = true := by decide
#print axioms neutral
#print axioms bounded
#print axioms positive
#print axioms optimum

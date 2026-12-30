import proofs.Template
open MinArc.Template
example : misses [2,2,7,2] 2 = 1 := by decide +kernel
example : misses [] 0 = 0 := by decide +kernel
example : price (.fork 5 (.leaf 1) (.leaf 3)) = 5 := by decide +kernel
example : price (.fork 20 (.leaf 1) (.leaf 3)) = 9 := by decide +kernel
example : adjust (scale/2) 1 1 = scale/2 := by decide +kernel
example : adjust 1 4095 0 = 1 := by decide +kernel
example : adjust (scale-1) 0 4095 = scale-1 := by decide +kernel

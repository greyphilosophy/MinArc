import proofs.SFX
open MinArc.SFX

example : check 0 [⟨.literal,190,0⟩] 0 190 = true := by decide
example : check 1 [⟨.literal,190,1⟩] 0 191 = false := by decide
example : check 0 [⟨.literal,190,0⟩] 1 190 = false := by decide
example : check 0 [⟨.literal,190,0⟩] 0 0 = false := by decide
example : (routes 1048576).length = 16 := by decide
example : (routes 67108865).length = 11 := by decide
#print axioms sound
#print axioms optimal
#print axioms extend
example : (routes 1048575).length = 12 := by decide
example : (routes 67108864).length = 16 := by decide
example : (priorRoutes 3141622).length = 15 := by decide
example : check 3141622 ((priorRoutes 3141622).map fun k => ⟨k,1,0⟩) 0 1 = false := by decide
#print axioms noRegression
example : (structuredRoutes 3141622).length = 21 := by decide
example : checkStructured 3141622 ((routes 3141622).map fun k => ⟨k,1,0⟩) 0 1 = false := by decide
example : checkStructured 3141622 ((structuredRoutes 3141622).map fun k => ⟨k,1,1⟩) 0 1 = false := by decide
#print axioms structuredNoRegression
#print axioms optimalTable
example : (causalRoutes 3141622).length = 26 := by decide
example : checkCausal 3141622 ((structuredRoutes 3141622).map fun k => ⟨k,1,0⟩) 0 1 = false := by decide
example : checkCausal 3141622 ((causalRoutes 3141622).map fun k => ⟨k,2,1⟩) 0 2 = false := by decide
#print axioms causalNoRegression

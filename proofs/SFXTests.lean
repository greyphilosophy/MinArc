import proofs.SFX
open MinArc.SFX

example : check 0 [⟨.literal,190,0⟩] 0 190 = true := by decide
example : check 1 [⟨.literal,190,1⟩] 0 191 = false := by decide
example : check 0 [⟨.literal,190,0⟩] 1 190 = false := by decide
example : check 0 [⟨.literal,190,0⟩] 0 0 = false := by decide
example : (routes 1048576).length = 15 := by decide
example : (routes 67108865).length = 11 := by decide
#print axioms sound
#print axioms optimal
#print axioms extend

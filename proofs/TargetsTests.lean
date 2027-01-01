import proofs.Targets
open MinArc.TargetRank MinArc.Targets

example : width 256 = 1 ∧ width 257 = 2 := by decide +kernel
example : ways 4 4 = 70 := by decide +kernel
example : width (ways 4 4) = 1 := by decide +kernel
example : 2 < uses [⟨4,[7]⟩, ⟨5,[7]⟩, ⟨3,[7]⟩] 7 := by decide +kernel

#print axioms roundTrip
#print axioms rankInjective
#print axioms shellFloor
#print axioms descriptionExclusion
#print axioms cardinalityExclusion
#print axioms membershipExclusion
#print axioms refinementDominance
#print axioms amortize
#print axioms bestPrimitive
#print axioms generate
#print axioms symbolic
#print axioms meetIff
#print axioms reachFloor
#print axioms bestFirst

#print axioms zeroBranch
#print axioms fast_eq

-- Given Calgary's measured bit counts, check the packed byte prices.
example : 4 + 2 + width (ways 526 242) = 92 := by
  rw [← fast_eq]
  decide +kernel

example : 4 + 4 + width (ways 345 39) + width (ways 181 203) = 79 := by
  rw [← fast_eq, ← fast_eq]
  decide +kernel

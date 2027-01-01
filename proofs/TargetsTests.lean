import proofs.Targets
open MinArc.TargetRank MinArc.Targets

private theorem widthEq (n k : Nat)
    (bounds : 2^(8*k) < n ∧ n ≤ 2^(8*(k+1))) : width n = k+1 := by
  have upper := (byteFits n (k+1)).mpr bounds.2
  have lower : ¬ width n ≤ k := fun h => Nat.not_le_of_gt bounds.1 ((byteFits n k).mp h)
  omega

example : width 256 = 1 ∧ width 257 = 2 :=
  ⟨widthEq 256 0 (by decide), widthEq 257 1 (by decide)⟩
example : ways 4 4 = 70 := by rw [← fast_eq]; decide +kernel
example : width (ways 4 4) = 1 := by rw [← fast_eq, widthEq _ 0 (by decide +kernel)]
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
  rw [← fast_eq, widthEq _ 85 (by decide +kernel)]

example : 4 + 4 + width (ways 345 39) + width (ways 181 203) = 79 := by
  rw [← fast_eq, ← fast_eq, widthEq (fast 39 345) 22 (by decide +kernel),
    widthEq (fast 203 181) 47 (by decide +kernel)]

import proofs.Witness
open MinArc.Witness
example : 511909 + 111406 = (623315 : Nat) := by decide
example : ¬ (511909 + 111406 < (623315 : Nat)) := by decide
example : 511909 + 111405 < (623315 : Nat) := by decide
#print axioms counterexample
#print axioms extension
#print axioms simulate
#print axioms residual
#print axioms certificate
example : 623315 + 10749 = (634064 : Nat) := by decide
example : 620375 + 10657 = (631032 : Nat) := by decide
example : 615311 + 15458 = (630769 : Nat) := by decide
example : 498866 + 13043 = (511909 : Nat) := by decide
example : 615311 + 8003 < (623315 : Nat) := by decide
example : ¬ (615311 + 8004 < (623315 : Nat)) := by decide
#print axioms calgary
#print axioms ambiguity
#print axioms taggedWitness
#print axioms noRepack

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

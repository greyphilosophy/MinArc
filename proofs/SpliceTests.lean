import proofs.Splice
open MinArc.Splice

example : 2955 + 495911 = (498866 : Nat) := by decide
example : 1 + 2947 + 1 + 495911 = (498860 : Nat) := by decide
example : 498860 + 5 < (498866 : Nat) := by decide
example : ¬ 498860 + 6 < (498866 : Nat) := by decide
example : choose (fun _ => none) [1] [1,2] [3] = [1,2] := by decide
example : choose (fun _ => some [1]) [1] [1,2] [3] = [3] := by decide

#print axioms roundTrip
#print axioms calgaryPayload
#print axioms threshold
#print axioms joinMinimal
#print axioms safeChoice
#print axioms rightEndpoint
#print axioms rawDominates
#print axioms synchronized

import proofs.Expansion
open MinArc.Expansion

#print axioms traversal
#print axioms noncausal
#print axioms permutation
#print axioms spatialRoundTrip
#print axioms numericRoundTrip
#print axioms residual
#print axioms generated
#print axioms minimum
#print axioms joint

def rev : Codec :=
  ⟨List.reverse,List.reverse,fun _ => List.length_reverse,fun x => List.reverse_reverse x⟩

example : (compile (.fork 2 (.atom rev) (.times 2 (.atom rev)))).enc [1,2,3,4,5] =
    [2,1,3,4,5] := by decide +kernel
example : rows [[1,2],[3,4],[5,6]] = [[5,6],[3,4],[1,2]] := by decide
example : select ⟨0,90,8,[]⟩ [⟨10,80,8,[]⟩,⟨8,76,8,[]⟩] = ⟨8,76,8,[]⟩ := by rfl
example : select ⟨0,90,8,[]⟩ [⟨10,80,8,[]⟩] = ⟨0,90,8,[]⟩ := by rfl
#print axioms MinArc.Expansion.numeric
#print axioms covers
#print axioms twoStage

-- Six measured minima after the per-program prediction choices.
def calgary : List Offer :=
  [⟨86,620116,231,[]⟩,⟨88,619878,231,[]⟩,⟨100,618020,231,[]⟩,
   ⟨100,617672,231,[]⟩,⟨92,643355,231,[]⟩,⟨104,641554,231,[]⟩]

example : price (select ⟨0,623060,231,[]⟩ calgary) = 618003 := by decide +kernel

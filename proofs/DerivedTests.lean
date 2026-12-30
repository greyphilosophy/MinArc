import proofs.Derived
open MinArc.Derived

example : recent 4097 4096 1 = true := by decide
example : recent 4098 4096 1 = false := by decide
example : recent 1 65536 0 = false := by decide
example : single false false = none ∧ single true true = none := by decide
example : Plan.parse 2 127 [true,false,false,false] = none := by decide
example : Plan.parse 2 128 [true,false,false,true,true,false,true] =
    some (.split .pass (.hard false true),[]) := by decide
example : adjust 536870912 4096 = 536870912 := by decide

#print axioms lastSeen
#print axioms exclusive
#print axioms causal
#print axioms reject
#print axioms escape
#print axioms Plan.parseEmit
#print axioms Plan.combined
#print axioms breakEven
#print axioms calgaryAccounting
#print axioms calgaryGain
#print axioms arithmeticBounds
#print axioms aging

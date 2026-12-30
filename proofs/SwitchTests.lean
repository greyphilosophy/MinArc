import proofs.Switch
open MinArc.Switch
-- Locally cheapest first row loses. Paying one bit more avoids a two-bit switch.
def row (a b : Nat) : Row := fun i => if i == 0 then a else if i == 1 then b else 100
example : best [row 10 11, row 60 10] none = 28 := by decide +kernel
example : best [row 10 20, row 60 10] none = 29 := by decide +kernel
example : best [] none = 0 := by rfl
example : packet 123 29 = 131 := by decide
#print axioms optimal
#print axioms packetOptimal
#print axioms selectorInverse
#print axioms menuOptimal

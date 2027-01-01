import proofs.Functions
open MinArc.Functions

def bytes (x : Bytes) := ByteArray.mk x.toArray

#eval show IO Unit from do
  let raw : Bytes := [0,1,255,128,17,0,1,43]
  for i in [:6] do
    for j in [:6] do
      let t := compose (layer i 2 233 67) (layer j 1 3 42)
      let wire := [1,2,i.toUInt8,2,0,233,67,j.toUInt8,1,0,3,42,1] ++ t.direct raw
      let some restored := decode (bytes wire) | throw (IO.userError "bad composition")
      unless restored.data.toList == raw do throw (IO.userError "wrong inverse")
  for bad in [[], [1,0], [1,1,6,1,0,1,1,1,2], [1,1,0,0,0,1,1,1,2],
              [1,1,0,1,0,1,1,2,2], [1,3,1], [1,1,0,1,0,1,1,1]] do
    unless (decode (bytes bad)).isNone do throw (IO.userError "bad schedule accepted")

-- Zero padding below index 0, as at each page reset. This identity holds
-- pointwise for every position and every possible byte sequence.
def lagXor (d : Nat) (x : Nat → UInt8) (i : Nat) :=
  x i ^^^ (if d ≤ i then x (i-d) else 0)

theorem fold_lag (x : Nat → UInt8) (d : Nat) :
    lagXor d (lagXor d x) = lagXor (2*d) x := by
  funext i
  simp only [lagXor]
  by_cases h : d ≤ i
  · by_cases k : 2*d ≤ i
    · rw [if_pos h, if_pos h, if_pos (show d ≤ i-d by omega), if_pos k,
          show i-d-d = i-2*d by omega]
      bv_decide
    · rw [if_pos h, if_pos h, if_neg (show ¬d ≤ i-d by omega), if_neg k]
      bv_decide
  · rw [if_neg h, if_neg h, if_neg (show ¬2*d ≤ i by omega)]
    bv_decide

#print axioms fold_lag

-- The actual Calgary function is lag 216 composed with itself. A zero
-- slope is excluded during fitting. The compact form uses lag 432.
example (x : Nat → UInt8) : lagXor 216 (lagXor 216 x) = lagXor 432 x :=
  fold_lag x 216

-- Exercise residual-dependent synthesis on a finite mathematical family.
def fitExample (xs : Bytes) : List Transform :=
  [layer 0 1 1 0, layer 0 1 3 (xs.headD 0), layer 1 1 1 0]

#eval show IO Unit from do
  let xs : Bytes := [7,28,91,24,79]
  let price := fun t : Transform => ((t.direct xs).filter (· != 0)).length
  let picked := synthesize fitExample id price xs
  unless price picked == 0 && picked.undo (picked.direct xs) == xs do
    throw (IO.userError "failed fitted example")

-- All stream prices (MFD1's common directory is added after selection).
def observed : List Nat := [
  3141661, 3141668,1020797,654315, 3141878,1021779,659989,
  3141889,3141884,1021878,1021873,659917,659912, 3141866,1021638,657114]

theorem calgary_cost :
    observed.min? = some 654315 ∧
    46 + 654269 + 143 = 654458 ∧
    46 + 24 + 192 + 659650 + 143 = 660055 ∧
    654458 + 26433 = 680891 ∧
    88 + 654269 + 143 + 16666 = 671166 := by decide

#print axioms calgary_cost

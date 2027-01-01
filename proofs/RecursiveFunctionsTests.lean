import proofs.RecursiveFunctions
open MinArc.Functions MinArc.Functions.Recursive

-- If every step is a first difference, a cubic sequence becomes
-- constant after three steps and sparse after a fourth.
def differences (_ : Bytes) := [layer 0 1 1 0]

#eval show IO Unit from do
  let x : Bytes := [1,4,10,20,35,56,84,120,165,220]
  let price := fun t : Transform => ((t.direct x).filter (· != 0)).length
  let a := search differences id x price 2
  let b := search differences id x price 4
  unless price b < price a && b.undo (b.direct x) == x do
    throw (IO.userError "depth search failed")
  for d in [1,2,3,4,8,16,32] do
    let op := layer 0 1 1 0
    let f := meaning (List.replicate d op)
    let program : Bytes := [1,d.toUInt8] ++ (List.replicate d [0,1,0,1,0]).flatten ++ [1]
    let some restored := decode (ByteArray.mk (program ++ f.direct x).toArray)
      | throw (IO.userError "rejected valid depth")
    unless restored.data.toList == x do throw (IO.userError "round trip mismatch")
  for d in [0,33,255] do
    let program : Bytes := ([1,d.toUInt8] : Bytes) ++ (List.replicate d ([0,1,0,1,0] : Bytes)).flatten ++ ([1,2] : Bytes)
    unless (decode (ByteArray.mk program.toArray)).isNone do
      throw (IO.userError "invalid depth accepted")

-- Measured stream bytes, excluding the common 143-byte file directory.
def prices : List Nat := [
  3141661, 3141668, 1020797, 654315,
  3141878, 1021779, 659989, 3141889,
  3141884, 1021878, 1021873, 659917,
  659912, 3141866, 1021638, 657114,
  3141905, 3141900, 1021894, 1021889,
  659933, 659928]

theorem charges :
    prices.min? = some 654315 ∧ prices.length = 22 ∧
    659650 + 46 + 24 + 192 + 143 = 660055 ∧
    659650 + 46 + 40 + 192 + 143 = 660071 ∧
    654315 + 143 + 26932 = 681390 ∧
    654357 + 143 + 16788 = 671288 := by decide

#print axioms charges

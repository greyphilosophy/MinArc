import proofs.Abstraction
open MinArc.V1 MinArc.V1.Abstraction

def checkBody (wire : Bytes) (expected : Option Bytes) : IO Unit := do
  unless unpack (ByteArray.mk wire.toArray) == expected do
    throw (IO.userError s!"MAB1 mismatch {wire}")

#eval do
  -- Nested calls and repeat, with state shared across block boundaries.
  checkBody [2,2,0,3,4,4,0,20,0,20,0,6,0,21,1,2,0,0,0,42]
    (some (List.replicate 16 42))
  checkBody [1,1,0,3,3,0,20,0,5,7] (some [14])
  checkBody [0,0,0,21,1,0] (some [21,1,0])
  checkBody [0,3,0,2,4,8] (some [8,8,8,8])
  checkBody [0,3,0,1,1,9,2] (some [1,3])
  checkBody [1,2,0,3,5,6,0,21,0,0,1,0,0,1] (some [0])
  for bad in [[], [0], [1,0,0,0,0], [0,1,0,3], [0,1,0,4],
              [0,1,0,0], [0,1,0,1], [0,2,0,2,3], [0,1,0,22],
              [0,2,0,20,0], [1,2,0,20,0,0,0], [0,2,0,21,0],
              [1,1,0,7,6,0,21,0,0,0,0,0],
              [1,2,0,7,7,6,0,21,0,0,0,0,1]] do
    checkBody bad none

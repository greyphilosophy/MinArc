import proofs.Mixer
open MinArc.V1 MinArc.Adaptive

example (p x : Bytes) (h : MinArc.V1.decode p = some x) :
    decodeV2 p = some x := preserves p x h
example (x : Bytes) : (solveV2 x).length ≤ (solve x).length := non_regression x
example (x : Bytes) : Shortest decodeV2 x (solveV2 x) := optimalV2 x
example (x : Bytes) (h : x.length < 256) :
    decodeV2 (online x) = some x := online_roundtrip x h
#guard decodeV2 [20] == none
#guard decodeV2 [20,0,1] == none
#guard decodeV2 (online [0,255,4,2,0,255]) == some [0,255,4,2,0,255]
#guard decodeV2 [0,20,7] == some [20,7]

example (x p : Bytes) (h : MinArc.V1.decode p = some x) :
    decodeV2 (improve x p) = some x ∧ (improve x p).length ≤ p.length :=
  improve_spec x p h
#guard improve [0,0,0] [2,3,0] == [20,3]
#guard improve (List.replicate 256 1) (literal (List.replicate 256 1)) == literal (List.replicate 256 1)
#guard (improve (List.replicate 32 65) (literal (List.replicate 32 65))).length < 33
#guard improve [0] [0,0] == [0,0]
example (n : UInt8) (nz : n ≠ 0) :
    Shortest decodeV2 (List.replicate n.toNat 0) [20,n] := zero_optimal n nz

import proofs.TransformBytes

namespace MinArc.TransformBytes.Examples

-- A single sparse exception, a bitmap, and the complete width-8 fallback.
example : quote 4096 [0,0,255] = 5 := by decide +kernel
example : quote 8 [1,255,0,2] = 4 := by decide +kernel
example : quote 7 [255,255,255,255,255,255,255] = 7 := by decide +kernel
example : quote 8 [0,0] = 0 := by decide +kernel
example : quote 8 [0,0] < quote 8 [0,0,1] := by decide +kernel
example : quote 8 [0,0] = quote 8 [0,0,0,0,0,0,0,0] := by decide +kernel

def page : Bytes := [0,1,128,255,31,3]
def program : List Op := [.delta 1, .zigzag, .xorLag 4]

example : run [.delta 2] page = [0,1,128,254,159,4] := by decide +kernel
example : run [.xorLag 1] page = [0,1,129,127,224,28] := by decide +kernel
example : run [.complement] page = [255,254,127,0,224,252] := by decide +kernel
example : run [.reverseBits] page = [0,128,1,255,248,192] := by decide +kernel
example : run [.zigzag] page = [0,2,255,1,62,6] := by decide +kernel
example : run [.unzigzag] page = [0,255,64,128,240,254] := by decide +kernel
example : run [.gray] page = [0,1,192,128,16,2] := by decide +kernel
example : run [.ungray] page = [0,1,255,170,21,2] := by decide +kernel
example : run program page = [0,2,254,254,64,53] := by decide +kernel
example : restore program [0,2,254,254,64,53] = page := by decide +kernel
example : run program [0,1,128,255] = [0,2,254,254] := by decide +kernel

#print axioms splitInverse
#print axioms highNonzero
#print axioms attained
#print axioms quoteMono
#print axioms bandBound
#print axioms narrowSample
#print axioms deltaLane
#print axioms lagSeeds
#print axioms restoreRun
#print axioms runRestore
#print axioms prefixBound
#print axioms prefixSharp
end MinArc.TransformBytes.Examples

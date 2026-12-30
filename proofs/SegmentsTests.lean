import proofs.Segments
open MinArc.Segments

-- Modulo-256 wrapping, a triple tap, a seed-only tail and a reverse seed.
example : correct ⟨.pair,1,false⟩ [250,10,4,15] = [250,10,0,1] := by decide +kernel
example : correct ⟨.triple,1,false⟩ [10,20,15,4] = [10,20,15,255] := by decide +kernel
example : correct ⟨.triple,2,false⟩ [5,4,3] = [5,4,3] := by decide +kernel
example : correct ⟨.previous,2,true⟩ [2,3,4,5] = [5,4,254,254] := by decide +kernel
example : expand ⟨.previous,2,true⟩ [5,4,254,254] = [2,3,4,5] := by decide +kernel

-- Direct cost 25 versus 6 + (5 + lag + n). At n=12 splitting wins;
-- at n=14 the deflated stream looks cheaper but its framing loses.
def twoRegions (n : Nat) : Menu where
  direct j := .plain (if j = 0 then 1 else 20)
  choices
    | 1 => [(1,.recurrence ⟨.pair,27,true⟩ n)]
    | _ => []

example : best (twoRegions 12) 2 = 24 := by
  simp [twoRegions, best, Record.bytes, MinArc.Bank.cheapest]
  decide +kernel
example : best (twoRegions 14) 2 = 25 := by
  simp [twoRegions, best, Record.bytes, MinArc.Bank.cheapest]
  decide +kernel
example : best (twoRegions 12) 0 = 0 := by rw [best]

#print axioms laneRange
#print axioms laneByte
#print axioms seedPrefix
#print axioms inverse
#print axioms reassemble
#print axioms optimal

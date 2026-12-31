import Std

namespace ParsonsTransport

-- d.cpp, the file name, the model, interval, checksum and both terminators
-- stay fixed. Only the zero-terminated ZPAQ comment's contents vary.
structure Candidate where
  data : ByteArray
  decoder : ByteArray

def cost (p : Candidate) := p.data.size + p.decoder.size + (1+4) + (6+4)

def route (i : Nat) : Bool :=
  decide (i % 12432 % 5576 < 200 ∧ i / 256 ≠ 384)

def stride (j : Nat) := if j < 4728 then 200 else 328

theorem causal (j : Nat) (h : 200 ≤ j) :
    stride j ≤ j ∧ j - stride j < j := by
  unfold stride
  split <;> omega

theorem delta (x past : BitVec 8) : (x - past) + past = x := by
  bv_decide

-- Price the physical byte arrays, without assuming successful decoding.
theorem exact (p : Candidate) (n : Nat)
    (data : p.data.size = 547670) (packed : p.decoder.size = 13776 + n) :
    cost p = 561461 + n := by
  unfold cost
  omega

theorem least (p q : Candidate) (n : Nat)
    (h : p.data.size = 547670) (k : p.decoder.size = 13776)
    (a : q.data.size = 547670) (b : q.decoder.size = 13776 + n) :
    cost p ≤ cost q ∧ cost p ≤ 561481 := by
  rw [exact p 0 h k, exact q n a b]
  omega

-- Equality of extracted source and payload suffices for any deterministic
-- build-and-run environment that ignores metadata. No C++ semantics axiom.
theorem transfer (extract : ByteArray → Option ByteArray)
    (run : ByteArray → ByteArray → Option (List ByteArray))
    (p q : Candidate) (same : p.data = q.data)
    (sameSource : extract p.decoder = extract q.decoder) :
    (extract p.decoder).bind (run p.data) =
    (extract q.decoder).bind (run q.data) := by rw [same,sameSource]

end ParsonsTransport

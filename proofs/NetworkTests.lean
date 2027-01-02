import proofs.NetworkUniversal
namespace MinArc.Network.Tests
open Term Packet Universal

def zero : Net := ⟨[], [], lit 0, []⟩

-- The observed first miss installs a new head. Repeated successes
-- add nothing. A subsequent zero undoes the edit.
def reactive : Plan :=
  ⟨zero, pair .sub (slot 0) (slot 1), [patch], []⟩

example : (learn reactive (start reactive) true).model = patch := by decide
example : (learn reactive (learn reactive (start reactive) true) false).model = zero := by decide
example : residual reactive (start reactive) [true,true,false,false] =
    [true,false,true,false] := by decide

def trial (p : Plan) (k : Nat) := (false :: emit p (List.replicate k true)).length

example : trial (frozen zero) 8 = 36 ∧ trial reactive 8 = 98 := by decide

set_option maxRecDepth 4096 in
example : trial (frozen zero) 128 = 276 ∧ trial reactive 128 = 128 := by decide

def loop : Micro.Program 2 := fun pc =>
  if pc.val = 0 then .incA 1 else .ask true 0 0

def loopNet := Micro.synth loop
example : send loopNet 3 [true,false] = none := by decide
theorem bindRound (n : Net) (k : Nat) (xs : List Bool)
    (h : (send n k xs).isSome = true) :
    (send n k xs).bind receive = some xs := by
  have e := (Option.some_get h).symm
  rw [e]
  exact timedRound n k xs _ e

example : (send loopNet 4 [true,false]).bind receive = some [true,false] :=
  bindRound loopNet 4 _ (by decide)
example : receive [] = none := by decide
example : receive [true,false] = none := by decide
example : receive [false,true] = none := by decide
example : Packet.unpackBits [false,true,true] = none := by decide
example : Code.decode (Code.bits (Code.net zero) ++ [false]) = none := by decide

end MinArc.Network.Tests

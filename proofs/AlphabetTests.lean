import proofs.Alphabet
open MinArc.Alphabet

def sampleTree := Tree.fork (.zero .wild) (.one .wild)
example : Tree.parse 8 (sampleTree.emit 8 ++ [true,false]) =
    some (sampleTree,[true,false]) := by decide
example : MinArc.Splice.dropForced Tree.forced Tree.next sampleTree
    [true,true,false] = some [true,false] := by decide
example : MinArc.Splice.dropForced Tree.forced Tree.next sampleTree
    [true,false,false] = none := by decide
example : Schedule.parse 2 127 [true,false,false,false] = none := by decide
example : Schedule.parse 2 128 [true,false,false,false] =
    some (.split .free .free,[]) := by decide
#print axioms Tree.parseEmit
#print axioms Tree.admissible
#print axioms Tree.sync
#print axioms Schedule.parseEmit
#print axioms Schedule.price
#print axioms MinArc.Alphabet.calgaryAccounting
#print axioms MinArc.Alphabet.calgaryGain

import proofs.Vocabulary
open MinArc.V1 MinArc.V1.Abstraction

def sample (xs : Bytes) := ByteArray.mk xs.toArray

#eval show IO Unit from do
  let expected := sample [65,66,67,68,69,70,255]
  -- One direct and one paged call, suffix and prefix arguments and escape.
  let good := sample [0,1,0,22, 2,0,1,255, 1,2, 1,2,65,66, 2,2,69,70,
                       1,67,2,0,68,255,255]
  unless accepted good expected 100 [good.size+36,101] do
    throw (IO.userError "certificate rejected")
  if accepted good expected 12 [good.size+36] || certified good (sample [65]) then
    throw (IO.userError "invalid certificate accepted")
  for bad in [[1,0,1,1,1,0,1,2], [1,0,0,0,1,0,1,5,1,3],
              [1,0,1,0,1,1,1,5,1], [0,0,0,1,1], [1,0,2,0,1,2],
              [1,0,1,0,1,3,1,9], [2,0,2,0,1,1,0,1,9,0,1,8]] do
    unless (decodeBody (sample ([0,1,0,22] ++ bad))).isNone do
      throw (IO.userError "invalid dispatch accepted")

-- Recorded charges in evidence/mab-vocabulary.json, before the common MFD1 table.
def alternatives : List Nat :=
  [2524059,2254343,1868209,1758518,1699823,1703264,
   2551335,2300226,1882977,1765739,1725347,1726928,
   2524059,2254343,1868209,1758518,1699823,1696239,1695741]

theorem calgary_bill :
    smallest 3141661 alternatives = 1695741 ∧
    44 + 254312 + 443075 + 15788 + 615527 + 304490 + 62505 = 1695741 ∧
    1695741 + 143 + 27159 = 1723043 ∧
    1695741 + 4082 = 1699823 ∧
    654357 + 143 < 1695741 + 143 := by decide

#print axioms calgary_bill

import proofs.SetCertificates
open MinArc.SetCertificates MinArc.TargetRank

#print axioms inclusion
#print axioms exclusion
#print axioms intersection
#print axioms difference
#print axioms dominance
#print axioms alphabetDominance
#print axioms localCertificate
#print axioms optimal

-- A cheap omitted edge invalidates the claimed price.
example : check [⟨0,1,4⟩,⟨0,1,3⟩] [⟨0,1,4⟩] [0,4] 1 4 = false := by native_decide
example : check [⟨0,1,4⟩] [] [0,4] 1 4 = false := by native_decide

namespace CalgarySets
-- OCSW side information only. No corpus data is required at build time.
def guidance : List Nat :=
   [192, 0, 0, 36, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 64, 0, 0, 1, 2, 0, 0, 2, 224, 4, 64, 4, 36, 66, 0, 128, 179, 0, 0, 0, 16, 0, 65, 192, 2, 4, 56, 84, 1, 30, 4, 5, 4, 13, 18, 2, 0, 28, 0, 41, 5, 255, 255, 255, 255, 239, 255, 255, 255, 242, 3, 0, 16, 143, 255, 247, 45, 108, 148, 18, 125, 67, 2, 162, 48, 135, 69, 3, 0, 238, 63, 242, 111, 255, 251, 251, 255]

def choose (n k : Nat) := fast k (n-k)

-- Recompute prices without the optimizer's set pruning.
def segment (bytes : List Nat) : Nat := Id.run do
  let digits := bytes.flatMap fun b => [b%4,b/4%4,b/16%4,b/64%4]
  let n := digits.length
  let count := fun i => digits.count i
  let mut best := n+10
  for mask in [1:16] do
    let alphabet := (List.range 4).filter fun i => mask.testBit i
    let m := alphabet.length
    if (alphabet.map count).sum == n then
      best := min best (2+width (m^n))
      if count (alphabet.getLast! ) > 0 then
        best := min best (2+width (m^n-(m-1)^n))
      for i in alphabet do
        let r := count i
        if r < 256 then
          best := min best (3+width (choose n r * (m-1)^(n-r)))
  let a := count 0
  let b := count 1
  let c := count 2
  if max a (max b c) < 256 then
    best := min best (5+width (choose n a * choose (n-a) b * choose (n-a-b) c))
  return best

def menu : List Edge := (List.range 24).flatMap fun i =>
  (List.range (min 16 (24-i))).map fun k =>
    ⟨i,i+k+1,segment ((guidance.drop (4*i)).take (4*(k+1)))⟩

def witness : List Edge := [⟨0,15,36⟩,⟨15,17,4⟩,⟨17,24,30⟩]
def potentials := [0,5,6,6,7,8,9,11,14,18,19,21,25,29,32,36,38,40,46,50,54,58,62,66,70]

theorem calgary : Path menu 24 70 ∧ ∀ c, Path menu 24 c → 70 ≤ c :=
  optimal menu witness potentials 24 70 (by native_decide)

#print axioms calgary
end CalgarySets

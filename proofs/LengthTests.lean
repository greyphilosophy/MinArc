import proofs.Length
open MinArc.V1
set_option maxRecDepth 8192

-- Independent expected answers. Empty, single, pair, literal, run, progression.
example : minLength [] = 0 := by decide
example : minLength [0] = 2 := by decide
example : minLength [0,255] = 3 := by decide
example : minLength [1,3,8] = 4 := by decide
example : minLength [9,9,9] = 3 := by decide
example : minLength (List.replicate 255 42) = 3 := by decide
example : minLength [1,2,3,4,5] = 4 := by decide
example : minLength [255,254,253,252] = 4 := by decide
example : fits [1,2,3,4,5] 3 = false := by decide
example : fits [1,2,3,4,5] 4 = true := by decide
example : fits (List.replicate 256 42) 3 = false := by decide
example : fits [1,2,3] 10000 = true := by decide
example : decode [0,1,2,3,4,5] = some [1,2,3,4,5] ∧
    minLength [1,2,3,4,5] < [0,1,2,3,4,5].length := by decide

-- Contract: existence, uniqueness and a yes/no answer for every budget.
example (x : Bytes) : ∃ n, ExactLength x n ∧ ∀ m, ExactLength x m → m = n := unique_length x
example (x : Bytes) (k : Nat) :
    fits x k = true ↔ ∃ p, decode p = some x ∧ p.length ≤ k := fits_iff x k
example (x : Bytes) : minLength x = (solve x).length := length_agrees x

example (n b : UInt8) (count : 3 ≤ n.toNat) (step : b ≠ 0) :
    minLength (scan 0 (List.replicate n.toNat b)) = 4 :=
  progression_length n b count step

-- Independent full enumeration through two bytes including malformed programs.
#guard (through 2).length == 65793
#guard (through 2).all fun p =>
  match decode p with
  | none => true
  | some x => minLength x ≤ p.length
#guard possible (fun p => decode p == some [255]) 2
#guard !(possible (fun p => decode p == some [1,2]) 2)
#guard minLength (scan 0 (List.replicate 255 255)) == 4
#guard minLength (scan 0 (List.replicate 255 0)) == 3

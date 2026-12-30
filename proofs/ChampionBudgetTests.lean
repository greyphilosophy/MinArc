import proofs.ChampionBudget
open MinArc.V1 MinArc.V1.Champion

-- All possible interior splits for the actual initial code word. Also test
-- both sides of each threshold, including carries between the high bytes.
def checkSplit (c z : Nat) : Bool :=
  let p := splitProgram (UInt8.ofNat (c / 256)) (UInt8.ofNat c)
  let word := [UInt8.ofNat (z / 16777216), UInt8.ofNat (z / 65536),
    UInt8.ofNat (z / 256), UInt8.ofNat z]
  decode (p ++ word) == some [if first c z then 1 else 0]

def runSplits (n : Nat) : IO Unit := do
  for c in [1:n+1] do
    for z in [0x69eaa6dd, c*65536-1, c*65536] do
      unless checkSplit c z do throw (IO.userError s!"split {c}, word {z}")

#eval runSplits 32

def main : IO Unit := do
  runSplits 65535
  IO.println "196605 V1 initial comparison tests passed"

-- Measured prices from evidence/champion-budget.json, in candidate order.
def measured : List Nat := [
  629923, 620535, 620144, 629895, 620507, 620116,
  629683, 620276, 619905, 629656, 620249, 619878,
  627680, 618445, 618047, 627653, 618418, 618020,
  627314, 618111, 617701, 627285, 618082, 617672,
  654149, 643728, 643385, 654119, 643698, 643355,
  652185, 641954, 641585, 652154, 641923, 641554]

theorem menu_floor : measured.length = 36 ∧ 617672 ∈ measured ∧
    ∀ n ∈ measured, 511909 + 105763 ≤ n := by
  simp [measured] <;> omega

theorem bills :
    498866 + 42370 + 197 = 511909 + 29524 ∧
    498866 + 1 + 13042 = 511909 ∧
    564307 = 511909 + 52398 ∧
    617672 + 100 + 88 + 143 = 618003 ∧
    618003 + 29751 = 511909 + 135845 ∧
    630769 = 511909 + 118860 := by decide
#print axioms menu_floor

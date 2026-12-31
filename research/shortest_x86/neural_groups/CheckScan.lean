import Floor

namespace NeuralGrouping

-- Use arbitrary precision Nat operations, independently of the host's
-- 64-bit multiplication. The C++ implementation checks for the same pair.
def tick (state : Nat × Nat) (u : Nat) : Nat × Nat :=
  let product := state.1 * u
  let drop := min 30 (product.log2 - 31)
  let d := 2^drop
  ((product + d - 1) / d, state.2 + (30-drop))

theorem roundUp (x d : Nat) (h : 0 < d) : x ≤ ((x+d-1)/d)*d := by
  have hm := Nat.mod_lt (x+d-1) h
  have hd := Nat.mod_add_div (x+d-1) d
  rw [Nat.mul_comm d] at hd
  omega

theorem advance {xs : List Nat} {v e : Nat} (p : Scan xs v e) (u : Nat) :
    Scan (u::xs) (tick (v,e) u).1 (tick (v,e) u).2 := by
  let drop := min 30 ((v*u).log2 - 31)
  have small : drop ≤ 30 := Nat.min_le_left _ _
  have key : 2^drop * 2^(30-drop) = scale := by
    rw [← Nat.pow_add, Nat.add_sub_of_le small]
    rfl
  apply Scan.step p
  change v*u*2^(30-drop) ≤ ((v*u + 2^drop - 1)/2^drop)*scale
  rw [← key, ← Nat.mul_assoc _ (2^drop)]
  exact Nat.mul_le_mul_right _ (roundUp _ _ (Nat.pow_pos (by decide)))

theorem foldScan (xs : List Nat) {prior : List Nat} {v e : Nat}
    (p : Scan prior v e) :
    let state := xs.foldl tick (v,e)
    Scan (xs.reverse ++ prior) state.1 state.2 := by
  induction xs generalizing prior v e with
  | nil => exact p
  | cons u xs ih =>
    simp only [List.reverse_cons, List.append_assoc, List.cons_append, List.nil_append,
               List.foldl_cons]
    exact ih (advance p u)

theorem checked (xs : List Nat) :
    let state := xs.foldl tick (2^31, 31)
    Scan xs.reverse state.1 state.2 := by
  simpa using foldScan xs Scan.init

end NeuralGrouping

open NeuralGrouping

-- Optional private replay. Each unsigned little-endian word is the
-- realized odd mass numerator, including the complement for a zero.
def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "expected private mass file")
  let data ← IO.FS.readBinFile file
  if data.size != 2*18014432 then throw (IO.userError "wrong decision count")
  let mut state := (2^31, 31)
  for i in [0:18014432] do
    let m := data[2*i]!.toNat + 256*data[2*i+1]!.toNat
    if m % 2 != 1 then throw (IO.userError "invalid mass")
    state := tick state (factor m)
  if state != (3601420975,3950119) then throw (IO.userError "scan mismatch")
  IO.println s!"{state.1} {state.2} {(state.2-32+7)/8}"

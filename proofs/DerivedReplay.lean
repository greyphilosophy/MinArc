import proofs.Derived
open MinArc MinArc.Derived

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected schedules")
  let mut regions := 0
  let mut bytes := 0
  let mut price := 0
  for row in (← IO.FS.readFile path).splitOn "\n" do
    if row.isEmpty then continue
    let [size,desc] := row.splitOn " " | throw (IO.userError "bad row")
    let some n := size.toNat? | throw (IO.userError "invalid length")
    unless n > 0 && n ≤ 16384 && desc.toList.all (fun c => c == '0' || c == '1') do
      throw (IO.userError "invalid region")
    let _ :: code := desc.toList.map (· == '1') | throw (IO.userError "missing soft flag")
    let some (plan,rest) := Plan.parse (n+1) n code | throw (IO.userError "bad plan")
    let some (tree,[]) := Alphabet.Schedule.parse (n+1) n rest | throw (IO.userError "bad alphabet")
    unless plan.emit ++ tree.emit == code do throw (IO.userError "replay mismatch")
    bytes := bytes + n
    regions := regions + 1
    price := price + code.length + 1
  IO.println s!"Verified {regions} schedules, {price} bits, {bytes} bytes"

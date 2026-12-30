import proofs.Alphabet
open MinArc.Alphabet

-- Validate actual descriptor boundaries against the Lean grammar. The
-- arithmetic decoder supplies each start offset, not the parsed syntax.
def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected schedule file")
  let mut bytes := 0
  let mut bits := 0
  let mut regions := 0
  for row in (← IO.FS.readFile path).splitOn "\n" do
    if row.isEmpty then continue
    let [size,desc] := row.splitOn " " | throw (IO.userError "bad row")
    let some n := size.toNat? | throw (IO.userError "bad length")
    unless n > 0 && n ≤ 16384 && desc.toList.all (fun c => c == '0' || c == '1') do
      throw (IO.userError "bad descriptor")
    let code := desc.toList.map (· == '1')
    let some (s,[]) := Schedule.parse (n+1) n code | throw (IO.userError "invalid schedule")
    unless s.emit == code do throw (IO.userError "encoding mismatch")
    bytes := bytes + n
    bits := bits + code.length
    regions := regions + 1
  IO.println s!"Verified {regions} descriptors, {bits} bits, {bytes} bytes"

import proofs.Functions

def main (args : List String) : IO Unit := do
  let src :: dst :: rest := args | throw (IO.userError "expected schedule and destination")
  let some output := MinArc.Functions.decode (← IO.FS.readBinFile src)
    | throw (IO.userError "invalid function schedule")
  if !rest.isEmpty then
    let target :: price :: first :: others := rest | throw (IO.userError "missing charges")
    let some costs := (first :: others).mapM String.toNat? | throw (IO.userError "invalid prices")
    let original ← IO.FS.readBinFile target
    unless original.data == output.data && costs.min? == price.toNat? do
      throw (IO.userError "failed function replay or menu minimum")
  IO.FS.writeBinFile dst output

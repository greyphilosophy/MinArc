import proofs.Vocabulary
open MinArc.V1.Abstraction

def main (args : List String) : IO Unit := do
  let src :: dst :: rest := args | throw (IO.userError "expected body and output")
  let data ← IO.FS.readBinFile src
  let some output := decodeBody data | throw (IO.userError "invalid MAB1 program")
  if !rest.isEmpty then
    let target :: first :: prices := rest | throw (IO.userError "expected target and prices")
    let some base := first.toNat? | throw (IO.userError "bad baseline")
    let some costs := prices.mapM String.toNat? | throw (IO.userError "bad price")
    let raw ← IO.FS.readBinFile target
    unless output.data == raw.data && smallest base costs == data.size + 36 do
      throw (IO.userError "MAB1 equivalence or minimum check failed")
  IO.FS.writeBinFile dst output

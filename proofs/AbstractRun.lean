import proofs.Abstraction
open MinArc.V1.Abstraction

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "expected body and output")
  let some output := unpack (← IO.FS.readBinFile src)
    | throw (IO.userError "invalid MAB1 program")
  IO.FS.writeBinFile dst (ByteArray.mk output.toArray)

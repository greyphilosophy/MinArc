import proofs.Mixer

def main (args : List String) : IO Unit := do
  let [src, dst] := args | throw (IO.userError "expected input and trace paths")
  let data ← IO.FS.readBinFile src
  let qs := MinArc.Adaptive.trace data.data.toList
  IO.FS.writeFile dst (String.intercalate " " (qs.map toString))

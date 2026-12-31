import Contexts

open Gln.Contexts
def traceFixture : IO Unit := do
  let data ← IO.FS.readBinFile "fixture"
  for mask in [0,1,2,4,8,16,31,17] do
    let qs := probabilitiesFor mask data.data.toList
    IO.FS.writeFile s!"q{mask}" (String.intercalate " " (qs.map toString))

#eval traceFixture

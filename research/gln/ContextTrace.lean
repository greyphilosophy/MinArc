import Contexts

open Gln Gln.Contexts

-- Enumerate every ordered pair, including window wrap and start-up.
def traceKeys : IO Unit := do
  let mut output := ByteArray.empty
  let mut prev : B := 0
  let mut ks := List.replicate features.length 0
  for a in List.finRange 256 do
    for b in List.finRange 256 do
      for x in [a,b] do
        ks := List.zipWith (fun f k => push f k prev x) features ks
        for k in ks do
          for j in [0,8,16,24] do
            output := output.push ((k >>> j).toUInt8)
        prev := x
  IO.FS.writeBinFile "keys.bin" output

#eval traceKeys

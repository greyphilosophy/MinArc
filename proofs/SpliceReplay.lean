import proofs.Splice

/- Executable evidence check. Probabilities and implicit decisions come from
   the external model. The two interval encoders below are independent of it. -/
namespace SpliceReplay
structure State where
  lo : Nat := 0
  hi : Nat := 0xffffffff
  out : ByteArray := ByteArray.empty

def push (s : State) (p b : Nat) : State := Id.run do
  let mid := s.lo + (s.hi - s.lo) * p / 65536
  let mut lo := if b == 1 then mid+1 else s.lo
  let mut hi := if b == 1 then s.hi else mid
  let mut out := s.out
  for _ in [:4] do
    if lo / 2^24 != hi / 2^24 then break
    out := out.push (lo / 2^24).toUInt8
    lo := lo * 256 % 2^32
    hi := (hi * 256 + 255) % 2^32
  return ⟨lo,hi,out⟩

def children : Array Nat := Id.run do
  let mut bits := Array.replicate 512 0
  for c in " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789\"'(),-.:;<>?".toUTF8.data do
    let mut k := 256+c.toNat
    for _ in [:8] do
      bits := bits.set! (k/2) (bits[k/2]! ||| (1 <<< (k%2)))
      k := k/2
  return bits

def replay (trace : String) (raw compact : ByteArray) : IO Unit := do
  let mut a : State := {}
  let mut b : State := {}
  let mut node := 1
  let mut count := 0
  let mut forced := 0
  let masks := children
  for line in trace.splitOn "\n" do
    if line.isEmpty then continue
    let [some i,_,_,_,_,_,some p,some y] := (line.splitOn ",").map String.toNat?
      | throw (IO.userError "bad row")
    if i >= 8192 then break
    unless 0 < p && p < 65536 && y < 2 do throw (IO.userError "bad probability or bit")
    a := push a p y
    let mask := masks[node]!
    unless mask == 3 || mask == 1 <<< y do throw (IO.userError "alphabet violation")
    if mask == 3 then b := push b p y else forced := forced + 1
    node := (2*node + y)
    if node >= 256 then node := 1
    count := count+1
  unless node == 1 && count == 65440 && forced == 12170 &&
      a.lo == 815800378 && a.hi == 847683408 && b.lo == 1194561280 &&
      b.hi == 1914183405 && a.out.size == 2955 && b.out.size == 2947 do
    throw (IO.userError "interval mismatch")
  let tail := raw.extract 2955 raw.size
  unless tail.size == 495911 && (tail.extract 0 4).data == #[0x30,0xc4,0xec,0x10] &&
      (a.out ++ tail).data == raw.data && (ByteArray.mk #[0x91] ++ b.out.push 0x48 ++ tail).data == compact.data do
    throw (IO.userError "payload mismatch")
  IO.println s!"Verified {count} coded bits, {forced} implied by alphabet, {raw.size} -> {compact.size}"
end SpliceReplay

def main (args : List String) : IO Unit := do
  let [trace,raw,compact] := args | throw (IO.userError "expected bits.csv d compact.ks")
  SpliceReplay.replay (← IO.FS.readFile trace) (← IO.FS.readBinFile raw) (← IO.FS.readBinFile compact)

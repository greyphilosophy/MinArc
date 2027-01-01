import proofs.ArithmeticCertificate

/-! Optional binding of the closed decoding witness to a local, unstripped
or stripped, non-PIE ELF64 file. No shell commands or disassembler. -/
namespace MinArc.ArithmeticCoder.X86.Linked

def word (file : ByteArray) (offset count : Nat) : Nat :=
  le ((List.range count).map fun i => (file[offset+i]?.getD 0).toNat)

def elfRead (file : ByteArray) : Option (Nat → Nat) := do
  guard (file.size ≥ 64)
  guard (word file 0 7 == 0x010102464c457f)
  guard (word file 16 4 == 0x003e0002)
  guard (word file 20 4 == 1 && word file 54 2 == 56)
  let ph := word file 32 8
  let count := word file 56 2
  guard (count ≤ 256 && ph+56*count ≤ file.size)
  let mut found := false
  for j in [:count] do
    let off := ph+56*j
    if word file off 4 == 1 then
      let va := word file (off+16) 8
      let len := word file (off+32) 8
      let mem := word file (off+40) 8
      let pos := word file (off+8) 8
      guard (len ≤ mem && pos + len ≤ file.size)
      if va < 0x403000 && va+mem > 0x401000 then
        guard (!found && va == 0x401000 && pos == 0x1000 && word file (off+4) 4 == 5)
        guard (len ≥ 0x16b4)
        found := true
  guard found
  return fun pc => if 0x401000 ≤ pc ∧ pc < 0x4026b4 then
    (file[pc-0x400000]?.getD 0).toNat else 256

/-- The theorem takes a byte array, with no external decoder or oracle. -/
def replayFile (file : ByteArray) (xs : List (Nat × Bool)) :=
  (elfRead file).bind fun read => replay read xs

theorem file_certificate (file : ByteArray) (read : Nat → Nat)
    (layout : elfRead file = some read) (valid : validate read = true)
    (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a)
    (w : 32*xs.length + 41 < W64) :
    replayFile file xs = some (Machine.wire xs,xs.map Prod.snd,true) := by
  unfold replayFile
  rw [layout]
  exact certificate read ((validate_iff read).mp valid) xs v w

def verifyFile (file : ByteArray) : IO Unit := do
  let some read := elfRead file | throw (IO.userError "Expected the pinned x86-64 ET_EXEC layout")
  unless validate read do
    for block in blocks do
      for i in [:block.bytes.length] do
        let a := block.start+i
        unless read a == block.bytes[i]! do
          throw (IO.userError s!"Instruction mismatch at virtual address {a}")
    throw (IO.userError "Rejected image")
  -- Negative controls for SHR, XOR and AND in the actual linked image.
  for a in [0x4025b7,0x401ca6,0x401b2f] do
    if validate (fun pc => if pc = a then read pc ^^^ 1 else read pc) then
      throw (IO.userError s!"Mutation accepted at {a}")
  let size := blocks.foldl (fun n b => n + b.bytes.length) 0
  IO.println s!"Matched {size} bytes in {blocks.length} blocks. Rejected all three mutations."

end MinArc.ArithmeticCoder.X86.Linked

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "Pass one path to the arithmetic ELF")
  MinArc.ArithmeticCoder.X86.Linked.verifyFile (← IO.FS.readBinFile path)

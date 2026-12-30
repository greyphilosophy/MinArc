import X86.Isa

open X86 X86.Decode X86.Insn

namespace MinArc

-- Expose the entire upstream processor transition system. No opcode allowlist.
def transition : Isa := x86Isa

-- Exact instruction boundaries. None includes ambiguous/unsupported encodings.
def semantics (d : Dialect) (bs : List Byte) : Option (Sem Unit) :=
  ((decode d).run bs).map Instr.run

theorem dispatch (d : Dialect) (bs : List Byte) (i : Instr)
    (h : (decode d).run bs = some i) :
    semantics d bs = some i.run := by
  simp [semantics,h]

-- Relate the two addressing modes at the working (post-fetch) IP.
-- This compares the effective offset before segmentation and paging.
def direct (a : Bits 64) : Address := ⟨.ds, .regs none none, a, .b64⟩
def relative (d : Bits 32) : Address := ⟨.ds, .rip, d.signExtend 64, .b64⟩

theorem sameOffset (e : Sem.Env) (r : Regs) (a : Bits 64) (d : Bits 32)
    (same : a = r.rip + d.signExtend 64) :
    effectiveAddress (direct a) e r = effectiveAddress (relative d) e r := by
  subst a
  change Prog.ret (Bits.zext 64 (Bits.zext 64 ((0#64 + 0#64) + (r.rip + d.signExtend 64))), r) =
    Prog.ret (Bits.zext 64 (Bits.zext 64 (r.rip + d.signExtend 64)), r)
  simp

def profile : Dialect :=
  { cpu := { vendor := .intel, cpuid := fun _ _ => ⟨0,0,0,0⟩,
             result := fun _ n _ => 0#n, lacksMsr := fun _ => true,
             features := [Feature.cmov,.sse,.sse2,.syscall].contains, vmx := .absent }
    mode := .long64, apxEnabled := false, allSegments := false }

end MinArc

-- Only map bytes to semantics. Never execute machine-code input.
def main (args : List String) : IO Unit := do
  for file in args do
    let mut n := 0
    let mut missed := 0
    for row in (← IO.FS.lines file) do
      let mut bytes := #[]
      for x in row.splitOn " " do
        let some b := x.toNat? | throw (IO.userError "invalid byte")
        if b > 255 then throw (IO.userError "byte too large")
        bytes := bytes.push (BitVec.ofNat 8 b)
      n := n + 1
      if (MinArc.semantics MinArc.profile bytes.toList).isNone then
        missed := missed + 1
        IO.eprintln s!"unresolved {row}"
    IO.println s!"{n} {missed}"

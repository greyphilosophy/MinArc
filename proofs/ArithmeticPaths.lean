import proofs.ArithmeticImage
namespace MinArc.ArithmeticCoder.X86.Linked
set_option maxRecDepth 1600
set_option maxHeartbeats 1600000
open Machine

def mask64 := 0x4000000040000000

def initial (l h p b x z : Nat) : CPU :=
  {lo := l, hi := h, si := p, dx := b, x := x, pending := z}

theorem starts (l h p b x z : Nat) :
    let s := initial l h p b x z
    (enc_entry.run s).pc = (if decide (p &&& 0xbfffffff = 0) then 0x402670 else 0x402592) ∧
    (dec_entry.run s).pc = (if decide (p &&& 0xbfffffff = 0) then 0x401cf0 else 0x401c46) := by
  exact ⟨rfl,rfl⟩

def esplit (l h p b x z : Nat) := enc_split.run (enc_entry.run (initial l h p b x z))
def dsplit (l h p x : Nat) := dec_split.run (dec_entry.run (initial l h p 0 x 0))

theorem split_results (l h p b x z : Nat) :
    let e := esplit l h p b x z
    let d := dsplit l h p x
    let m := rcx l h p
    (e.ax,e.cx,e.dx,e.bp,e.pc) = (l,m,h,b,if !decide (b = 0) then 0x402660 else 0x4025c2) ∧
    (d.ax,d.cx,d.dx,d.r13,d.pc) = (l,m,h,(!decide (x < m)).toNat,
      if !decide (x < m) then 0x401ce8 else 0x401c78) := by
  exact ⟨rfl,rfl⟩


def view (s : CPU) := (s.ax,s.dx,s.lo,s.hi,s.x,s.pending,s.fault)

def prepareE (e : CPU) :=
  enc_mask.run (if e.pc = enc_high.start then enc_high.run e else enc_low.run e)
def prepareD (d : CPU) :=
  dec_mask.run (if decide (d.pc = dec_high.start) then dec_high.run d else dec_low.run d)

theorem cuts (l h p x z : Nat) (b : Bool) :
    let m := rcx l h p
    let e := prepareE (esplit l h p b.toNat x z)
    let t := storeCut l h m b
    (view e,e.pc,e.bx,e.r12,e.bp) =
      ((t.1,t.2,t.1,t.2,x,z,false),enc_head.start,mask64,0,b.toNat) := by
  cases b <;> rfl

def en (l h x z b : Nat) : CPU :=
  {ax := l, dx := h, lo := l, hi := h, x := x, pending := z, bx := mask64, bp := b}
def dn (l h x a b : Nat) : CPU :=
  {ax := l, dx := h, lo := l, hi := h, x := x, input := a, r12 := mask64, r13 := b}

def sign (l h : Nat) := (l ^^^ h).testBit 31
def under (l h : Nat) := decide (((l ||| (h <<< 32)) &&& mask64) = QUARTER)

theorem guards (l h x z a b : Nat) :
    let e := enc_head.run (en l h x z b)
    let d := dec_head.run (dn l h x a b)
    (e.pc,d.pc) = (if sign l h then enc_cross.start else enc_emit.start,
                    if sign l h then dec_cross.start else dec_normal.start) ∧
    ((enc_cross.run e).pc,(dec_cross.run d).pc) =
      (if !under l h then enc_ret.start else enc_under.start,
       if !under l h then dec_ret.start else dec_under.start) := by
  unfold sign under mask64 QUARTER
  exact ⟨rfl,rfl⟩

def eround (s : CPU) (delayed : Bool) :=
  let t := enc_head.run s
  if delayed then enc_under.run (enc_cross.run t) else enc_emit.run t
def dround (s : CPU) (delayed : Bool) :=
  let t := dec_head.run s
  if delayed then dec_under.run (dec_cross.run t) else dec_normal.run t

def flip (v : Nat) (delay : Bool) := if delay then v ^^^ QUARTER else v

theorem ebranch (l h x z b : Nat) (delay : Bool) :
    let s := eround (en l h x z b) delay
    (s.pc,s.ax,s.dx,s.x,s.pending,s.calls,s.fault) =
    (enc_scale.start,flip l delay,flip h delay,flip x delay,
     if delay then (z+1)%W64 else 0,
     if delay then [] else [⟨0x402500,0,l/2^0x1f,h,z⟩],false) := by
  cases delay <;> rfl

theorem ereturn (l h x z b : Nat) :
    let s := enc_ret.run (enc_cross.run (enc_head.run (en l h x z b)))
    (s.pc,s.ax,s.lo,s.hi,s.x,s.pending) = (0,b,l,h,x,z) := by rfl

theorem dreturn (l h x a b : Nat) :
    let s := dec_ret.run (dec_cross.run (dec_head.run (dn l h x a b)))
    (s.pc,s.ax,s.lo,s.hi,s.x) = (0,b,l,h,x) := by rfl

theorem escale (l h x z b : Nat) (delay : Bool) :
    let s := enc_scale.run (eround (en l h x z b) delay)
    let L := shift (flip l delay) 0
    let H := shift (flip h delay) 1
    (view s,s.pc,s.bp,s.bx,s.r12) =
      ((L,H,L,H,flip x delay,if delay then (z+1)%W64 else 0,false),enc_head.start,b,mask64,0) := by
  simp only [shift,Nat.mul_two,Nat.add_zero]
  cases delay <;> rfl

theorem dscale (l h x a b : Nat) (delay : Bool) :
    let t := dround (dn l h x a b) delay
    let s := dec_scale.run t
    let L := shift (flip l delay) 0
    let H := shift (flip h delay) 1
    (t.pc,view s,s.pc,s.r13,s.r12,s.bx,s.calls) =
      (dec_scale.start,(L,H,L,H,(a+flip x delay*2)%W32,0,false),dec_head.start,b,mask64,0,
        [⟨0x401ad0,24,1,flip h delay,0⟩]) := by
  have eq (v : Nat) : shift v 0 = (v+v)%W32 := by simp [shift,Nat.mul_two]
  have eq' (v : Nat) : shift v 1 = (v+v+1)%W32 := by simp [shift,Nat.mul_two]
  simp only [eq,eq']
  cases delay <;> rfl


theorem decFork (l h p x : Nat) (b : Bool) :
    let s := dsplit l h p x
    let d := dec_mask.run (if b then dec_high.run s else dec_low.run s)
    let t := storeCut l h (rcx l h p) b
    (view d,d.pc,d.r12,d.bx,d.r13) =
      ((t.1,t.2,t.1,t.2,x,0,false),dec_head.start,mask64,0,(!decide (x < rcx l h p)).toNat) := by
  cases b <;> rfl

theorem decCuts (l h p x : Nat) :
    let b := decide (rcx l h p ≤ x)
    let d := prepareD (dsplit l h p x)
    let t := storeCut l h (rcx l h p) b
    (view d,d.pc,d.r12,d.bx,d.r13) =
      ((t.1,t.2,t.1,t.2,x,0,false),dec_head.start,mask64,0,b.toNat) := by
  let s := dsplit l h p x
  let b := decide (rcx l h p ≤ x)
  have pc : s.pc = (if !decide (x < rcx l h p) then 0x401ce8 else 0x401c78) := rfl

  have u : (!decide (x < rcx l h p)) = b := Bool.eq_iff_iff.mpr (by simp [b])
  rw [u] at pc
  have j : decide (s.pc = dec_high.start) = b := by
    rw [pc]; change decide ((if b then 0x401ce8 else 0x401c78) = 0x401ce8) = b
    cases b <;> decide
  have k := decFork l h p x b
  dsimp only at k ⊢
  unfold prepareD
  rw [j]
  rw [u] at k
  exact k

theorem bypass_paths (l h p b x z : Nat) :
    let a := initial l h p b x z
    let e := enc_bypass.run (enc_entry.run a)
    let d := dec_ret.run (dec_bypass.run (dec_entry.run a))
    let expected := (decide (p = QUARTER)).toNat
    (e.pc,(enc_ret.run e).ax,d.pc,d.ax) =
      (if !decide (expected = b) then enc_abort.start else enc_ret.start,b,0,expected) := by
  rfl

theorem joins (l h m : Nat) (b : Bool) :
    (if b then enc_high.run {lo:=l,hi:=h,cx:=m} else enc_low.run {lo:=l,hi:=h,cx:=m}).pc = enc_mask.start ∧
    (if b then dec_high.run {lo:=l,hi:=h,cx:=m} else dec_low.run {lo:=l,hi:=h,cx:=m}).pc = dec_mask.start := by
  cases b <;> exact ⟨rfl,rfl⟩

end MinArc.ArithmeticCoder.X86.Linked

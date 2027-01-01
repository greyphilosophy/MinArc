import proofs.ArithmeticImage

namespace MinArc.ArithmeticCoder.X86.Linked
set_option maxRecDepth 1800
set_option maxHeartbeats 1200000

theorem size_code (a b : Nat) :
    let s := size_body.run {di := a,si := b}
    (s.ax,s.pc) = ((b+W64-a)%W64,0) := by rfl

theorem index_code (a i : Nat) :
    let s := index_body.run {di := a,si := i}
    (s.ax,s.pc) = ((a+i)%W64,0) := by rfl

theorem emit_first_code (b z : Nat) :
    let s := emit_first.run {si := b,pending := z}
    (s.pc,s.bp,s.r12,s.bx,s.pending,s.calls) =
    (if decide (z = 0) then emit_ret.start else emit_pad.start,
     b ^^^ 1,24,0,z,[⟨put_entry.start,24,b,1,z⟩]) := by rfl

theorem emit_loop_code (b z : Nat) :
    let s := emit_loop.run {bp := b ^^^ 1,r12 := 24,pending := z}
    let k := wrap (z+W64-1)
    (s.pc,s.bp,s.r12,s.bx,s.pending,s.calls) =
    (if !decide (k = 0) then 0x402530 else 0x402546,
     b ^^^ 1,24,0,k,[⟨put_entry.start,24,b ^^^ 1,1,z⟩]) := by rfl

theorem finish_code (l z : Nat) :
    let s := finish_body.run {lo := l,pending := z}
    (s.pc,s.pending,s.calls) = (0,0,
      [⟨put_entry.start,24,0,32,0⟩,⟨emit_first.start,0,l/2^30,0,(z+1)%W64⟩]) := by rfl

def remaining (n p : Nat) := (((n+W64-0)%W64*8+0)%W64+W64-p)%W64

theorem check_code (n p v : Nat) :
    let s := check_entry.run {size := n,pos := p,input := v}
    let r := remaining n p
    let a := wrap (r+W64-2)
    let t := check_read.run s
    (s.pc,s.si,t.pc,t.calls) =
      (if (!decide (a < 7) && !decide (a = 7)) then 0x401be2 else 0x401bcd,r,
       if !decide (v = 0) then 0x401be2 else 0x401bda,
       [⟨get_entry.start,24,r,0,0⟩]) := by rfl

theorem check_range (n p : Nat) (w : n*8 < W64) (v : p ≤ n*8) :
    (check_entry.run {size := n,pos := p}).pc = check_read.start ↔
      2 ≤ n*8-p ∧ n*8-p ≤ 9 := by
  have r : remaining n p = n*8-p := by unfold remaining W64 at *; omega
  have a := congrArg Prod.fst (check_code n p 0)
  let f (i : Nat) := if (!decide (i < 7) && !decide (i = 7)) then 0x401be2 else 0x401bcd
  have eq (i : Nat) : f i = 0x401bcd ↔ i ≤ 7 := by
    unfold f
    split <;> rename_i cond <;> simp at cond <;> omega
  change (check_entry.run _).pc = f (wrap (remaining n p+W64-2)) at a
  rw [a,r,wrap_eq]
  exact (eq _).trans (padding_cmp (n*8-p) (by omega))

def bitPos (p : Nat) := (0xffffffff - p%W32) &&& 7

theorem bitPos_eq (p : Nat) : bitPos p = 7-p%8 := by
  unfold bitPos W32
  rw [show 7 = 2^3-1 by decide,Nat.and_two_pow_sub_one_eq_mod]
  omega

theorem get_setup_code (p n k : Nat) :
    let s := get_entry.run {di := 24,si := k,pos := p,size := n}
    let t := get_setup.run s
    (s.pc,t.pc,t.ax,t.dx,t.r9,t.r10,t.r11,t.di) =
      (if decide (k=0) then get_empty.start else get_setup.start,get_head.start,0,p,24,
       (((n+W64-0)%W64)*8+0)%W64,(p+((k+W32-1)%W32)+1)%W64,0) := by rfl

def reader (p limit stop acc octet : Nat) : CPU :=
  {pos := p,dx := p,r9 := 24,r10 := limit,r11 := stop,ax := acc,byte := octet}

def readNext (p acc octet : Nat) :=
  ((octet / 2^(bitPos p % 32) &&& 1)+(acc+acc)%W32)%W32

theorem get_step_code (p limit stop acc octet : Nat) :
    let s := get_head.run (reader p limit stop acc octet)
    let t := get_step.run s
    let q := (p+1)%W64
    (s.pc,t.pc,t.reads,t.ax,t.pos,t.dx,t.r9,t.r10,t.r11,t.di,t.fault) =
      (if !decide (p < limit) then 0x401b53 else get_step.start,
       if !decide (q = stop) then get_head.start else get_ret.start,
       [(0 + p/2^3)%W64],readNext p acc octet,q,q,24,limit,stop,0,false) := by rfl

theorem put_setup_code (p v n : Nat) :
    let s := put_entry.run {di := 24,pos := p,si := v,dx := n}
    let t := put_setup.run s
    (s.pc,t.pc,t.r14,t.bx,t.bp,t.r13,t.r12) =
      (if decide (n=0) then put_empty.start else put_setup.start,put_head.start,
       (n+W32-1)%W32,p,v,24,15) := by rfl

def writer (p v i octet : Nat) : CPU :=
  {pos := p,bx := p,r14 := i,bp := v,byte := octet,r13 := 24,r12 := 15}

theorem put_head_code (p v i octet : Nat) :
    let s := put_head.run (writer p v i octet)
    let t := put_grow.run s
    (s.pc,t.pc,t.byte,t.calls,t.bx,t.r14,t.bp,t.r13,t.r12) =
      (if !decide (p &&& 7 = 0) then put_step.start else put_grow.start,
       put_step.start,0,[⟨0x402440,24,15,0,0⟩],p,i,v,24,15) := by rfl

def insert (p v i octet : Nat) :=
  octet ||| ((((v / 2^(i%32) &&& 1) <<< (bitPos p%32))%W32)%256)

theorem put_step_code (p v i octet : Nat) :
    let t := put_step.run (writer p v i octet)
    let q := (p+1)%W64
    (t.pc,t.byte,t.pos,t.bx,t.r14,t.bp,t.r13,t.r12,t.calls,t.fault) =
      (if decide (i<1) then put_ret.start else put_head.start,
       insert p v i octet,q,q,(i+W32-1)%W32,v,24,15,[⟨0x402080,24,0,0,0⟩],false) := by rfl

end MinArc.ArithmeticCoder.X86.Linked

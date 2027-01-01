import proofs.ArithmeticX86Flow

/-! Finite, exact-encoding x86-64 subset for the linked arithmetic driver.
The register projection retains live lanes, observable memory, live flags
and call events. Addresses for AC and Bits are offsets 0 and 24. Stack
bookkeeping and vector allocation are outside the projection. -/
namespace MinArc.ArithmeticCoder.X86.Linked

structure Event where
  target : Nat
  self : Nat
  arg : Nat
  count : Nat
  pending : Nat
  deriving DecidableEq, Repr

structure CPU where
  pc : Nat := 0
  ax : Nat := 0
  bx : Nat := 0
  cx : Nat := 0
  dx : Nat := 0
  si : Nat := 0
  di : Nat := 0
  bp : Nat := 0
  sp : Nat := 0
  r8 : Nat := 0
  r9 : Nat := 0
  r10 : Nat := 0
  r11 : Nat := 0
  r12 : Nat := 0
  r13 : Nat := 0
  r14 : Nat := 0
  lo : Nat := 0
  hi : Nat := 0
  x : Nat := 0
  pending : Nat := 0
  pos : Nat := 0
  size : Nat := 0
  byte : Nat := 0
  tmp : Nat := 0
  input : Nat := 0
  calls : List Event := []
  reads : List Nat := []
  fault : Bool := false
  zf : Bool := false
  cf : Bool := false
  sf : Bool := false

def load32 (s : CPU) : Nat → Nat
  | 0 => s.lo
  | 4 => s.hi
  | 8 => s.x
  | _ => 0

def load64 (s : CPU) : Nat → Nat
  | 0 => s.lo ||| (s.hi <<< 32)
  | 16 => s.pending
  | 24 => 0
  | 32 => s.size
  | 48 => s.pos
  | _ => 0

def store (s : CPU) (addr v : Nat) : CPU :=
  match addr with
  | 0 => {s with lo := v}
  | 4 => {s with hi := v}
  | 8 => {s with x := v}
  | 16 => {s with pending := v}
  | 48 => {s with pos := v}
  | _ => {s with fault := true}

def le : List Nat → Nat
  | [] => 0
  | b::bs => b + 256 * le bs

def relative (next : Nat) (disp : List Nat) : Nat :=
  let modulus := 256 ^ disp.length
  if le disp < modulus/2 then next + le disp else next + le disp - modulus

/-- Calls at the projection boundary. A byte supplied by the caller is
    the byte at the recorded read index. 256 is the abstract back pointer. -/
def invoke (s : CPU) (target : Nat) : CPU :=
  let event : Event := ⟨target,s.di,s.si,s.dx,s.pending⟩
  if target = 0x401580 then {s with ax := (s.si + W64 - s.di) % W64} else
  if target = 0x401a50 then {s with ax := (s.di + s.si) % W64} else
  if target = 0x402500 then {s with pending := 0, calls := event :: s.calls} else
  if target = 0x402460 then {s with calls := event :: s.calls} else
  if target = 0x401ad0 then {s with ax := s.input, calls := event :: s.calls} else
  if target = 0x402080 then {s with ax := 256, calls := event :: s.calls} else
  if target = 0x402440 then {s with byte := s.tmp, calls := event :: s.calls} else
  {s with fault := true}

structure Instr where
  bytes : List Nat
  act : CPU → CPU
  site : Option Nat := none

def plain (bytes : List Nat) (f : CPU → CPU) : Instr :=
  ⟨bytes, fun s => f {s with pc := s.pc + bytes.length},none⟩

def jump (site target : Nat) (opcode disp : List Nat) (cond : CPU → Bool)
    (_ : relative (site + (opcode ++ disp).length) disp = target) : Instr :=
  ⟨opcode ++ disp, fun s =>
    {s with pc := if cond s then target else site + (opcode ++ disp).length}, some site⟩

def call (site target opcode : Nat) (disp : List Nat)
    (_ : relative (site+5) disp = target) : Instr :=
  ⟨opcode::disp, fun s =>
    let t := invoke {s with pc := site+5} target
    if opcode = 0xe9 then {t with pc := 0} else t, some site⟩

def placed : Nat → List Instr → Bool
  | _, [] => true
  | pc, op::rest =>
    (op.site.isNone || op.site == some pc) && placed (pc + op.bytes.length) rest

structure Block where
  start : Nat
  ops : List Instr

def Block.run (b : Block) (s : CPU) : CPU :=
  b.ops.foldl (fun t op => op.act t) {s with pc := b.start}

def Block.bytes (b : Block) := b.ops.flatMap Instr.bytes

/-- Sealing the modulus prevents expensive conversion of open terms.
    The equation is supplied by the same kernel-checked witness. -/
private opaque lane64 : { f : Nat → Nat // ∀ v, f v = v % W64 } :=
  ⟨fun v => v % W64,fun _ => rfl⟩

def wrap (v : Nat) := lane64.val v
theorem wrap_eq (v : Nat) : wrap v = v % W64 := lane64.property v

-- push r12
def x4154 : Instr := plain [0x41,0x54] id

-- push rbp
def x55 : Instr := plain [0x55] id

-- mov ebp,edx
def x89d5 : Instr := plain [0x89,0xd5] fun s => {s with bp := s.dx}

-- push rbx
def x53 : Instr := plain [0x53] id

-- test esi,0xbfffffff
def xf7c6ffffffbf : Instr := plain [0xf7,0xc6,0xff,0xff,0xff,0xbf] fun s => {s with zf := decide (s.si &&& 0xbfffffff = 0)}

-- je 402670
def x0f84de000000 : Instr := jump 0x40258c 0x402670 [0xf,0x84] [0xde,0x0,0x0,0x0] (fun s => s.zf) (by decide)

-- mov r12,rdi
def x4989fc : Instr := plain [0x49,0x89,0xfc] fun s => {s with r12 := s.di}

-- mov edi,DWORD PTR [rdi]
def x8b3f : Instr := plain [0x8b,0x3f] fun s => {s with di := (load32 s (s.di))}

-- mov ecx,DWORD PTR [r12+0x4]
def x418b4c2404 : Instr := plain [0x41,0x8b,0x4c,0x24,0x4] fun s => {s with cx := (load32 s (s.r12 + 0x4))}

-- mov rax,rdi
def x4889f8 : Instr := plain [0x48,0x89,0xf8] fun s => {s with ax := s.di}

-- mov rdx,rcx
def x4889ca : Instr := plain [0x48,0x89,0xca] fun s => {s with dx := s.cx}

-- add rcx,0x1
def x4883c101 : Instr := plain [0x48,0x83,0xc1,0x1] fun s => {s with cx := (s.cx + 0x1) % W64}

-- sub rcx,rdi
def x4829f9 : Instr := plain [0x48,0x29,0xf9] fun s => {s with cx := (s.cx + W64 - s.di) % W64}

-- mov edi,0x40000000
def xbf00000040 : Instr := plain [0xbf,0x0,0x0,0x0,0x40] fun s => {s with di := 0x40000000}

-- sub edi,esi
def x29f7 : Instr := plain [0x29,0xf7] fun s => {s with di := (s.di + W32 - s.si) % W32}

-- imul rcx,rdi
def x480fafcf : Instr := plain [0x48,0xf,0xaf,0xcf] fun s => {s with cx := (s.cx * s.di) % W64}

-- shr rcx,0x1e
def x48c1e91e : Instr := plain [0x48,0xc1,0xe9,0x1e] fun s => {s with cx := s.cx / 2^0x1e}

-- add ecx,eax
def x01c1 : Instr := plain [0x1,0xc1] fun s => {s with cx := (s.cx + s.ax) % W32}

-- test ebp,ebp
def x85ed : Instr := plain [0x85,0xed] fun s => {s with zf := decide (s.bp = 0)}

-- jne 402660
def x0f859e000000 : Instr := jump 0x4025bc 0x402660 [0xf,0x85] [0x9e,0x0,0x0,0x0] (fun s => !s.zf) (by decide)

-- lea edx,[rcx-0x1]
def x8d51ff : Instr := plain [0x8d,0x51,0xff] fun s => {s with dx := (s.cx + W32 - 0x1) % W32}

-- mov DWORD PTR [r12+0x4],edx
def x4189542404 : Instr := plain [0x41,0x89,0x54,0x24,0x4] fun s => store s (s.r12 + 0x4) (s.dx)

-- movabs rbx,0x4000000040000000
def x48bb0000004000000040 : Instr := plain [0x48,0xbb,0x0,0x0,0x0,0x40,0x0,0x0,0x0,0x40] fun s => {s with bx := 0x4000000040000000}

-- jmp 402639
def xeb63 : Instr := jump 0x4025d4 0x402639 [0xeb] [0x63] (fun _ => true) (by decide)

-- data16 cs nop WORD PTR [rax+rax*1+0x0]
def x66662e0f1f840000000000 : Instr := plain [0x66,0x66,0x2e,0xf,0x1f,0x84,0x0,0x0,0x0,0x0,0x0] id

-- nop WORD PTR [rax+rax*1+0x0]
def x660f1f840000000000 : Instr := plain [0x66,0xf,0x1f,0x84,0x0,0x0,0x0,0x0,0x0] id

-- mov rcx,QWORD PTR [r12]
def x498b0c24 : Instr := plain [0x49,0x8b,0xc,0x24] fun s => {s with cx := (load64 s (s.r12))}

-- and rcx,rbx
def x4821d9 : Instr := plain [0x48,0x21,0xd9] fun s => {s with cx := s.cx &&& s.bx}

-- cmp rcx,0x40000000
def x4881f900000040 : Instr := plain [0x48,0x81,0xf9,0x0,0x0,0x0,0x40] fun s => {s with zf := decide (s.cx = 0x40000000), cf := decide (s.cx < 0x40000000)}

-- jne 40267f
def x756f : Instr := jump 0x40260e 0x40267f [0x75] [0x6f] (fun s => !s.zf) (by decide)

-- xor DWORD PTR [r12+0x8],0x40000000
def x418174240800000040 : Instr := plain [0x41,0x81,0x74,0x24,0x8,0x0,0x0,0x0,0x40] fun s => store s (s.r12 + 0x8) ((load32 s (s.r12 + 0x8)) ^^^ 0x40000000)

-- xor eax,0x40000000
def x3500000040 : Instr := plain [0x35,0x0,0x0,0x0,0x40] fun s => {s with ax := s.ax ^^^ 0x40000000}

-- xor edx,0x40000000
def x81f200000040 : Instr := plain [0x81,0xf2,0x0,0x0,0x0,0x40] fun s => {s with dx := s.dx ^^^ 0x40000000}

-- add QWORD PTR [r12+0x10],0x1
def x498344241001 : Instr := plain [0x49,0x83,0x44,0x24,0x10,0x1] fun s => store s (s.r12 + 0x10) (((load64 s (s.r12 + 0x10)) + 0x1) % W64)

-- add eax,eax
def x01c0 : Instr := plain [0x1,0xc0] fun s => {s with ax := (s.ax + s.ax) % W32}

-- lea edx,[rdx+rdx*1+0x1]
def x8d541201 : Instr := plain [0x8d,0x54,0x12,0x1] fun s => {s with dx := (s.dx + s.dx + 0x1) % W32}

-- mov DWORD PTR [r12],eax
def x41890424 : Instr := plain [0x41,0x89,0x4,0x24] fun s => store s (s.r12) (s.ax)

-- mov edi,eax
def x89c7 : Instr := plain [0x89,0xc7] fun s => {s with di := s.ax}

-- xor edi,edx
def x31d7 : Instr := plain [0x31,0xd7] fun s => {s with di := s.di ^^^ s.dx, sf := (s.di ^^^ s.dx).testBit 31}

-- js 402600
def x78c1 : Instr := jump 0x40263d 0x402600 [0x78] [0xc1] (fun s => s.sf) (by decide)

-- shr eax,0x1f
def xc1e81f : Instr := plain [0xc1,0xe8,0x1f] fun s => {s with ax := s.ax / 2^0x1f}

-- mov rdi,r12
def x4c89e7 : Instr := plain [0x4c,0x89,0xe7] fun s => {s with di := s.r12}

-- mov esi,eax
def x89c6 : Instr := plain [0x89,0xc6] fun s => {s with si := s.ax}

-- call 402500
def xe8b4feffff : Instr := call 0x402647 0x402500 0xe8 [0xb4,0xfe,0xff,0xff] (by decide)

-- mov eax,DWORD PTR [r12]
def x418b0424 : Instr := plain [0x41,0x8b,0x4,0x24] fun s => {s with ax := (load32 s (s.r12))}

-- mov edx,DWORD PTR [r12+0x4]
def x418b542404 : Instr := plain [0x41,0x8b,0x54,0x24,0x4] fun s => {s with dx := (load32 s (s.r12 + 0x4))}

-- jmp 40262a
def xebd3 : Instr := jump 0x402655 0x40262a [0xeb] [0xd3] (fun _ => true) (by decide)

-- mov DWORD PTR [r12],ecx
def x41890c24 : Instr := plain [0x41,0x89,0xc,0x24] fun s => store s (s.r12) (s.cx)

-- mov eax,ecx
def x89c8 : Instr := plain [0x89,0xc8] fun s => {s with ax := s.cx}

-- jmp 4025ca
def xe95fffffff : Instr := jump 0x402666 0x4025ca [0xe9] [0x5f,0xff,0xff,0xff] (fun _ => true) (by decide)

-- nop DWORD PTR [rax+rax*1+0x0]
def x0f1f440000 : Instr := plain [0xf,0x1f,0x44,0x0,0x0] id

-- xor eax,eax
def x31c0 : Instr := plain [0x31,0xc0] fun s => {s with ax := 0}

-- cmp esi,0x40000000
def x81fe00000040 : Instr := plain [0x81,0xfe,0x0,0x0,0x0,0x40] fun s => {s with zf := decide (s.si = 0x40000000), cf := decide (s.si < 0x40000000)}

-- sete al
def x0f94c0 : Instr := plain [0xf,0x94,0xc0] fun s => {s with ax := s.zf.toNat}

-- cmp eax,edx
def x39d0 : Instr := plain [0x39,0xd0] fun s => {s with zf := decide (s.ax = s.dx), cf := decide (s.ax < s.dx)}

-- jne 402686
def x7507 : Instr := jump 0x40267d 0x402686 [0x75] [0x7] (fun s => !s.zf) (by decide)

-- mov eax,ebp
def x89e8 : Instr := plain [0x89,0xe8] fun s => {s with ax := s.bp}

-- pop rbx
def x5b : Instr := plain [0x5b] id

-- pop rbp
def x5d : Instr := plain [0x5d] id

-- pop r12
def x415c : Instr := plain [0x41,0x5c] id

-- ret
def xc3 : Instr := plain [0xc3] fun s => {s with pc := 0}

-- call 401090
def xe805eaffff : Instr := call 0x402686 0x401090 0xe8 [0x5,0xea,0xff,0xff] (by decide)

-- push r13
def x4155 : Instr := plain [0x41,0x55] id

-- sub rsp,0x8
def x4883ec08 : Instr := plain [0x48,0x83,0xec,0x8] id

-- je 401cf0
def x0f84aa000000 : Instr := jump 0x401c40 0x401cf0 [0xf,0x84] [0xaa,0x0,0x0,0x0] (fun s => s.zf) (by decide)

-- mov rbx,rdi
def x4889fb : Instr := plain [0x48,0x89,0xfb] fun s => {s with bx := s.di}

-- xor r13d,r13d
def x4531ed : Instr := plain [0x45,0x31,0xed] fun s => {s with r13 := 0}

-- mov ecx,DWORD PTR [rbx+0x4]
def x8b4b04 : Instr := plain [0x8b,0x4b,0x4] fun s => {s with cx := (load32 s (s.bx + 0x4))}

-- cmp DWORD PTR [rbx+0x8],ecx
def x394b08 : Instr := plain [0x39,0x4b,0x8] fun s => {s with zf := decide ((load32 s (s.bx + 0x8)) = s.cx), cf := decide ((load32 s (s.bx + 0x8)) < s.cx)}

-- setae r13b
def x410f93c5 : Instr := plain [0x41,0xf,0x93,0xc5] fun s => {s with r13 := (!s.cf).toNat}

-- jae 401ce8
def x7370 : Instr := jump 0x401c76 0x401ce8 [0x73] [0x70] (fun s => !s.cf) (by decide)

-- mov DWORD PTR [rbx+0x4],edx
def x895304 : Instr := plain [0x89,0x53,0x4] fun s => store s (s.bx + 0x4) (s.dx)

-- movabs r12,0x4000000040000000
def x49bc0000004000000040 : Instr := plain [0x49,0xbc,0x0,0x0,0x0,0x40,0x0,0x0,0x0,0x40] fun s => {s with r12 := 0x4000000040000000}

-- jmp 401cda
def xeb50 : Instr := jump 0x401c88 0x401cda [0xeb] [0x50] (fun _ => true) (by decide)

-- nop WORD PTR [rax+rax*1+0x0]
def x660f1f440000 : Instr := plain [0x66,0xf,0x1f,0x44,0x0,0x0] id

-- mov rcx,QWORD PTR [rbx]
def x488b0b : Instr := plain [0x48,0x8b,0xb] fun s => {s with cx := (load64 s (s.bx))}

-- and rcx,r12
def x4c21e1 : Instr := plain [0x4c,0x21,0xe1] fun s => {s with cx := s.cx &&& s.r12}

-- jne 401cfd
def x755e : Instr := jump 0x401c9d 0x401cfd [0x75] [0x5e] (fun s => !s.zf) (by decide)

-- mov ebp,DWORD PTR [rbx+0x8]
def x8b6b08 : Instr := plain [0x8b,0x6b,0x8] fun s => {s with bp := (load32 s (s.bx + 0x8))}

-- xor ebp,0x40000000
def x81f500000040 : Instr := plain [0x81,0xf5,0x0,0x0,0x0,0x40] fun s => {s with bp := s.bp ^^^ 0x40000000}

-- mov DWORD PTR [rbx+0x8],ebp
def x896b08 : Instr := plain [0x89,0x6b,0x8] fun s => store s (s.bx + 0x8) (s.bp)

-- lea rdi,[rbx+0x18]
def x488d7b18 : Instr := plain [0x48,0x8d,0x7b,0x18] fun s => {s with di := (s.bx + 0x18) % W64}

-- mov esi,0x1
def xbe01000000 : Instr := plain [0xbe,0x1,0x0,0x0,0x0] fun s => {s with si := 0x1}

-- mov DWORD PTR [rbx],eax
def x8903 : Instr := plain [0x89,0x3] fun s => store s (s.bx) (s.ax)

-- lea eax,[rdx+rdx*1+0x1]
def x8d441201 : Instr := plain [0x8d,0x44,0x12,0x1] fun s => {s with ax := (s.dx + s.dx + 0x1) % W32}

-- mov DWORD PTR [rbx+0x4],eax
def x894304 : Instr := plain [0x89,0x43,0x4] fun s => store s (s.bx + 0x4) (s.ax)

-- call 401ad0
def xe801feffff : Instr := call 0x401cca 0x401ad0 0xe8 [0x1,0xfe,0xff,0xff] (by decide)

-- mov edx,DWORD PTR [rbx+0x4]
def x8b5304 : Instr := plain [0x8b,0x53,0x4] fun s => {s with dx := (load32 s (s.bx + 0x4))}

-- lea eax,[rax+rbp*2]
def x8d0468 : Instr := plain [0x8d,0x4,0x68] fun s => {s with ax := (s.ax + s.bp * 2) % W32}

-- mov DWORD PTR [rbx+0x8],eax
def x894308 : Instr := plain [0x89,0x43,0x8] fun s => store s (s.bx + 0x8) (s.ax)

-- mov eax,DWORD PTR [rbx]
def x8b03 : Instr := plain [0x8b,0x3] fun s => {s with ax := (load32 s (s.bx))}

-- xor esi,edx
def x31d6 : Instr := plain [0x31,0xd6] fun s => {s with si := s.si ^^^ s.dx, sf := (s.si ^^^ s.dx).testBit 31}

-- js 401c90
def x78b0 : Instr := jump 0x401cde 0x401c90 [0x78] [0xb0] (fun s => s.sf) (by decide)

-- jmp 401cb6
def xebd1 : Instr := jump 0x401ce3 0x401cb6 [0xeb] [0xd1] (fun _ => true) (by decide)

-- nop DWORD PTR [rax]
def x0f1f00 : Instr := plain [0xf,0x1f,0x0] id

-- mov DWORD PTR [rbx],ecx
def x890b : Instr := plain [0x89,0xb] fun s => store s (s.bx) (s.cx)

-- jmp 401c7e
def xeb90 : Instr := jump 0x401cec 0x401c7e [0xeb] [0x90] (fun _ => true) (by decide)

-- xchg ax,ax
def x6690 : Instr := plain [0x66,0x90] id

-- sete r13b
def x410f94c5 : Instr := plain [0x41,0xf,0x94,0xc5] fun s => {s with r13 := s.zf.toNat}

-- add rsp,0x8
def x4883c408 : Instr := plain [0x48,0x83,0xc4,0x8] id

-- mov eax,r13d
def x4489e8 : Instr := plain [0x44,0x89,0xe8] fun s => {s with ax := s.r13}

-- pop r13
def x415d : Instr := plain [0x41,0x5d] id

-- lea r12,[rdi+0x18]
def x4c8d6718 : Instr := plain [0x4c,0x8d,0x67,0x18] fun s => {s with r12 := (s.di + 0x18) % W64}

-- mov edx,0x1
def xba01000000 : Instr := plain [0xba,0x1,0x0,0x0,0x0] fun s => {s with dx := 0x1}

-- mov ebp,esi
def x89f5 : Instr := plain [0x89,0xf5] fun s => {s with bp := s.si}

-- xor ebp,0x1
def x83f501 : Instr := plain [0x83,0xf5,0x1] fun s => {s with bp := s.bp ^^^ 0x1}

-- call 402460
def xe843ffffff : Instr := call 0x402518 0x402460 0xe8 [0x43,0xff,0xff,0xff] (by decide)

-- cmp QWORD PTR [rbx+0x10],0x0
def x48837b1000 : Instr := plain [0x48,0x83,0x7b,0x10,0x0] fun s => {s with zf := decide ((load64 s (s.bx + 0x10)) = 0x0), cf := decide ((load64 s (s.bx + 0x10)) < 0x0)}

-- je 402546
def x7422 : Instr := jump 0x402522 0x402546 [0x74] [0x22] (fun s => s.zf) (by decide)

-- nop
def x90 : Instr := plain [0x90] id

-- mov esi,ebp
def x89ee : Instr := plain [0x89,0xee] fun s => {s with si := s.bp}

-- call 402460
def xe821ffffff : Instr := call 0x40253a 0x402460 0xe8 [0x21,0xff,0xff,0xff] (by decide)

-- sub QWORD PTR [rbx+0x10],0x1
def x48836b1001 : Instr := plain [0x48,0x83,0x6b,0x10,0x1] fun s => {(store s (s.bx + 0x10) (wrap ((load64 s (s.bx + 0x10)) + W64 - 0x1))) with zf := decide (wrap ((load64 s (s.bx + 0x10)) + W64 - 0x1) = 0)}

-- jne 402530
def x75ea : Instr := jump 0x402544 0x402530 [0x75] [0xea] (fun s => !s.zf) (by decide)

-- mov esi,DWORD PTR [rdi]
def x8b37 : Instr := plain [0x8b,0x37] fun s => {s with si := (load32 s (s.di))}

-- add QWORD PTR [rdi+0x10],0x1
def x4883471001 : Instr := plain [0x48,0x83,0x47,0x10,0x1] fun s => store s (s.di + 0x10) (((load64 s (s.di + 0x10)) + 0x1) % W64)

-- shr esi,0x1e
def xc1ee1e : Instr := plain [0xc1,0xee,0x1e] fun s => {s with si := s.si / 2^0x1e}

-- call 402500
def xe85dfeffff : Instr := call 0x40269e 0x402500 0xe8 [0x5d,0xfe,0xff,0xff] (by decide)

-- mov edx,0x20
def xba20000000 : Instr := plain [0xba,0x20,0x0,0x0,0x0] fun s => {s with dx := 0x20}

-- xor esi,esi
def x31f6 : Instr := plain [0x31,0xf6] fun s => {s with si := 0}

-- jmp 402460
def xe9acfdffff : Instr := call 0x4026af 0x402460 0xe9 [0xac,0xfd,0xff,0xff] (by decide)

-- push r14
def x4156 : Instr := plain [0x41,0x56] id

-- mov rdx,rdi
def x4889fa : Instr := plain [0x48,0x89,0xfa] fun s => {s with dx := s.di}

-- mov rsi,QWORD PTR [rdi+0x20]
def x488b7720 : Instr := plain [0x48,0x8b,0x77,0x20] fun s => {s with si := (load64 s (s.di + 0x20))}

-- mov rdi,QWORD PTR [rdi+0x18]
def x488b7f18 : Instr := plain [0x48,0x8b,0x7f,0x18] fun s => {s with di := (load64 s (s.di + 0x18))}

-- call 401580
def xe8c9f9ffff : Instr := call 0x401bb2 0x401580 0xe8 [0xc9,0xf9,0xff,0xff] (by decide)

-- lea rsi,[rax*8+0x0]
def x488d34c500000000 : Instr := plain [0x48,0x8d,0x34,0xc5,0x0,0x0,0x0,0x0] fun s => {s with si := (s.ax * 8 + 0x0) % W64}

-- sub rsi,QWORD PTR [rdx+0x30]
def x482b7230 : Instr := plain [0x48,0x2b,0x72,0x30] fun s => {s with si := (s.si + W64 - (load64 s (s.dx + 0x30))) % W64}

-- lea rax,[rsi-0x2]
def x488d46fe : Instr := plain [0x48,0x8d,0x46,0xfe] fun s => {s with ax := wrap (s.si + W64 - 0x2)}

-- cmp rax,0x7
def x4883f807 : Instr := plain [0x48,0x83,0xf8,0x7] fun s => {s with zf := decide (s.ax = 0x7), cf := decide (s.ax < 0x7)}

-- ja 401be2
def x7715 : Instr := jump 0x401bcb 0x401be2 [0x77] [0x15] (fun s => !s.cf && !s.zf) (by decide)

-- lea rdi,[rdx+0x18]
def x488d7a18 : Instr := plain [0x48,0x8d,0x7a,0x18] fun s => {s with di := (s.dx + 0x18) % W64}

-- call 401ad0
def xe8fafeffff : Instr := call 0x401bd1 0x401ad0 0xe8 [0xfa,0xfe,0xff,0xff] (by decide)

-- test eax,eax
def x85c0 : Instr := plain [0x85,0xc0] fun s => {s with zf := decide (s.ax = 0)}

-- jne 401be2
def x7508 : Instr := jump 0x401bd8 0x401be2 [0x75] [0x8] (fun s => !s.zf) (by decide)

-- pop r14
def x415e : Instr := plain [0x41,0x5e] id

-- test esi,esi
def x85f6 : Instr := plain [0x85,0xf6] fun s => {s with zf := decide (s.si = 0)}

-- je 401b50
def x747c : Instr := jump 0x401ad2 0x401b50 [0x74] [0x7c] (fun s => s.zf) (by decide)

-- mov r9,rdi
def x4989f9 : Instr := plain [0x49,0x89,0xf9] fun s => {s with r9 := s.di}

-- mov ecx,esi
def x89f1 : Instr := plain [0x89,0xf1] fun s => {s with cx := s.si}

-- mov rdi,QWORD PTR [rdi]
def x488b3f : Instr := plain [0x48,0x8b,0x3f] fun s => {s with di := (load64 s (s.di))}

-- mov rsi,QWORD PTR [r9+0x8]
def x498b7108 : Instr := plain [0x49,0x8b,0x71,0x8] fun s => {s with si := (load64 s (s.r9 + 0x8))}

-- call 401580
def xe894faffff : Instr := call 0x401ae7 0x401580 0xe8 [0x94,0xfa,0xff,0xff] (by decide)

-- mov rdx,QWORD PTR [r9+0x18]
def x498b5118 : Instr := plain [0x49,0x8b,0x51,0x18] fun s => {s with dx := (load64 s (s.r9 + 0x18))}

-- lea r10,[rax*8+0x0]
def x4c8d14c500000000 : Instr := plain [0x4c,0x8d,0x14,0xc5,0x0,0x0,0x0,0x0] fun s => {s with r10 := (s.ax * 8 + 0x0) % W64}

-- lea eax,[rcx-0x1]
def x8d41ff : Instr := plain [0x8d,0x41,0xff] fun s => {s with ax := (s.cx + W32 - 0x1) % W32}

-- lea r11,[rdx+rax*1+0x1]
def x4c8d5c0201 : Instr := plain [0x4c,0x8d,0x5c,0x2,0x1] fun s => {s with r11 := (s.dx + s.ax + 0x1) % W64}

-- cmp rdx,r10
def x4c39d2 : Instr := plain [0x4c,0x39,0xd2] fun s => {s with zf := decide (s.dx = s.r10), cf := decide (s.dx < s.r10)}

-- jae 401b53
def x733e : Instr := jump 0x401b13 0x401b53 [0x73] [0x3e] (fun s => !s.cf) (by decide)

-- mov rsi,rdx
def x4889d6 : Instr := plain [0x48,0x89,0xd6] fun s => {s with si := s.dx}

-- lea r8d,[rax+rax*1]
def x448d0400 : Instr := plain [0x44,0x8d,0x4,0x0] fun s => {s with r8 := (s.ax + s.ax) % W32}

-- mov ecx,edx
def x89d1 : Instr := plain [0x89,0xd1] fun s => {s with cx := s.dx % W32}

-- add rdx,0x1
def x4883c201 : Instr := plain [0x48,0x83,0xc2,0x1] fun s => {s with dx := (s.dx + 0x1) % W64}

-- shr rsi,0x3
def x48c1ee03 : Instr := plain [0x48,0xc1,0xee,0x3] fun s => {s with si := s.si / 2^0x3}

-- not ecx
def xf7d1 : Instr := plain [0xf7,0xd1] fun s => {s with cx := 0xffffffff - s.cx}

-- call 401a50
def xe823ffffff : Instr := call 0x401b28 0x401a50 0xe8 [0x23,0xff,0xff,0xff] (by decide)

-- and ecx,0x7
def x83e107 : Instr := plain [0x83,0xe1,0x7] fun s => {s with cx := s.cx &&& 0x7}

-- movzx eax,BYTE PTR [rax]
def x0fb600 : Instr := plain [0xf,0xb6,0x0] fun s => {s with ax := s.byte, reads := s.ax :: s.reads}

-- mov QWORD PTR [r9+0x18],rdx
def x49895118 : Instr := plain [0x49,0x89,0x51,0x18] fun s => store s (s.r9 + 0x18) (s.dx)

-- sar eax,cl
def xd3f8 : Instr := plain [0xd3,0xf8] fun s => {s with ax := s.ax / 2^(s.cx % 32)}

-- and eax,0x1
def x83e001 : Instr := plain [0x83,0xe0,0x1] fun s => {s with ax := s.ax &&& 0x1}

-- add eax,r8d
def x4401c0 : Instr := plain [0x44,0x1,0xc0] fun s => {s with ax := (s.ax + s.r8) % W32}

-- cmp rdx,r11
def x4c39da : Instr := plain [0x4c,0x39,0xda] fun s => {s with zf := decide (s.dx = s.r11), cf := decide (s.dx < s.r11)}

-- jne 401b10
def x75cc : Instr := jump 0x401b42 0x401b10 [0x75] [0xcc] (fun s => !s.zf) (by decide)

-- nop DWORD PTR [rax+0x0]
def x0f1f4000 : Instr := plain [0xf,0x1f,0x40,0x0] id

-- test edx,edx
def x85d2 : Instr := plain [0x85,0xd2] fun s => {s with zf := decide (s.dx = 0)}

-- je 4024f0
def x0f8488000000 : Instr := jump 0x402462 0x4024f0 [0xf,0x84] [0x88,0x0,0x0,0x0] (fun s => s.zf) (by decide)

-- lea r14d,[rdx-0x1]
def x448d72ff : Instr := plain [0x44,0x8d,0x72,0xff] fun s => {s with r14 := (s.dx + W32 - 0x1) % W32}

-- mov r13,rdi
def x4989fd : Instr := plain [0x49,0x89,0xfd] fun s => {s with r13 := s.di}

-- sub rsp,0x10
def x4883ec10 : Instr := plain [0x48,0x83,0xec,0x10] id

-- mov rbx,QWORD PTR [rdi+0x18]
def x488b5f18 : Instr := plain [0x48,0x8b,0x5f,0x18] fun s => {s with bx := (load64 s (s.di + 0x18))}

-- lea r12,[rsp+0xf]
def x4c8d64240f : Instr := plain [0x4c,0x8d,0x64,0x24,0xf] fun s => {s with r12 := (s.sp + 0xf) % W64}

-- jmp 4024c2
def xeb3a : Instr := jump 0x402486 0x4024c2 [0xeb] [0x3a] (fun _ => true) (by decide)

-- nop DWORD PTR [rax+rax*1+0x0]
def x0f1f840000000000 : Instr := plain [0xf,0x1f,0x84,0x0,0x0,0x0,0x0,0x0] id

-- mov rdi,r13
def x4c89ef : Instr := plain [0x4c,0x89,0xef] fun s => {s with di := s.r13}

-- call 402080
def xe8e8fbffff : Instr := call 0x402493 0x402080 0xe8 [0xe8,0xfb,0xff,0xff] (by decide)

-- mov ecx,r14d
def x4489f1 : Instr := plain [0x44,0x89,0xf1] fun s => {s with cx := s.r14}

-- mov rdx,rax
def x4889c2 : Instr := plain [0x48,0x89,0xc2] fun s => {s with dx := s.ax}

-- shr eax,cl
def xd3e8 : Instr := plain [0xd3,0xe8] fun s => {s with ax := s.ax / 2^(s.cx % 32)}

-- mov ecx,ebx
def x89d9 : Instr := plain [0x89,0xd9] fun s => {s with cx := s.bx % W32}

-- shl eax,cl
def xd3e0 : Instr := plain [0xd3,0xe0] fun s => {s with ax := (s.ax <<< (s.cx % 32)) % W32}

-- or BYTE PTR [rdx],al
def x0802 : Instr := plain [0x8,0x2] fun s => {s with byte := s.byte ||| (s.ax % 256), fault := s.fault || decide (s.dx ≠ 256)}

-- mov rax,QWORD PTR [r13+0x18]
def x498b4518 : Instr := plain [0x49,0x8b,0x45,0x18] fun s => {s with ax := (load64 s (s.r13 + 0x18))}

-- lea rbx,[rax+0x1]
def x488d5801 : Instr := plain [0x48,0x8d,0x58,0x1] fun s => {s with bx := (s.ax + 0x1) % W64}

-- mov QWORD PTR [r13+0x18],rbx
def x49895d18 : Instr := plain [0x49,0x89,0x5d,0x18] fun s => store s (s.r13 + 0x18) (s.bx)

-- sub r14d,0x1
def x4183ee01 : Instr := plain [0x41,0x83,0xee,0x1] fun s => {s with r14 := (s.r14 + W32 - 0x1) % W32, cf := decide (s.r14 < 1)}

-- jb 4024e0
def x721e : Instr := jump 0x4024c0 0x4024e0 [0x72] [0x1e] (fun s => s.cf) (by decide)

-- test bl,0x7
def xf6c307 : Instr := plain [0xf6,0xc3,0x7] fun s => {s with zf := decide (s.bx &&& 0x7 = 0)}

-- jne 402490
def x75c9 : Instr := jump 0x4024c5 0x402490 [0x75] [0xc9] (fun s => !s.zf) (by decide)

-- mov rsi,r12
def x4c89e6 : Instr := plain [0x4c,0x89,0xe6] fun s => {s with si := s.r12}

-- mov BYTE PTR [rsp+0xf],0x0
def xc644240f00 : Instr := plain [0xc6,0x44,0x24,0xf,0x0] fun s => {s with tmp := 0}

-- call 402440
def xe869ffffff : Instr := call 0x4024d2 0x402440 0xe8 [0x69,0xff,0xff,0xff] (by decide)

-- mov rbx,QWORD PTR [r13+0x18]
def x498b5d18 : Instr := plain [0x49,0x8b,0x5d,0x18] fun s => {s with bx := (load64 s (s.r13 + 0x18))}

-- jmp 402490
def xebb3 : Instr := jump 0x4024db 0x402490 [0xeb] [0xb3] (fun _ => true) (by decide)

-- add rsp,0x10
def x4883c410 : Instr := plain [0x48,0x83,0xc4,0x10] id

-- mov rax,rsi
def x4889f0 : Instr := plain [0x48,0x89,0xf0] fun s => {s with ax := s.si}

-- sub rax,rdi
def x4829f8 : Instr := plain [0x48,0x29,0xf8] fun s => {s with ax := (s.ax + W64 - s.di) % W64}

-- lea rax,[rdi+rsi*1]
def x488d0437 : Instr := plain [0x48,0x8d,0x4,0x37] fun s => {s with ax := (s.di + s.si) % W64}

end MinArc.ArithmeticCoder.X86.Linked

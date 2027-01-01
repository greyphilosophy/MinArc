import proofs.ArithmeticISA

namespace MinArc.ArithmeticCoder.X86.Linked

/-- Encodings are a decoding witness. Each instruction supplies both the
bytes to consume and their semantics. No disassembler is used in replay. -/
def enc_entry : Block := ⟨0x402580, [x4154, x55, x89d5, x53, xf7c6ffffffbf,
    x0f84de000000]⟩
def enc_split : Block := ⟨0x402592, [x4989fc, x8b3f, x418b4c2404, x4889f8, x4889ca,
    x4883c101, x4829f9, xbf00000040, x29f7, x480fafcf,
    x48c1e91e, x01c1, x85ed, x0f859e000000]⟩
def enc_low : Block := ⟨0x4025c2, [x8d51ff, x4189542404]⟩
def enc_mask : Block := ⟨0x4025ca, [x48bb0000004000000040, xeb63]⟩
def enc_pad : Block := ⟨0x4025d6, [x66662e0f1f840000000000, x66662e0f1f840000000000, x66662e0f1f840000000000, x660f1f840000000000]⟩
def enc_cross : Block := ⟨0x402600, [x498b0c24, x4821d9, x4881f900000040, x756f]⟩
def enc_under : Block := ⟨0x402610, [x418174240800000040, x3500000040, x81f200000040, x498344241001]⟩
def enc_scale : Block := ⟨0x40262a, [x01c0, x8d541201, x41890424, x4189542404]⟩
def enc_head : Block := ⟨0x402639, [x89c7, x31d7, x78c1]⟩
def enc_emit : Block := ⟨0x40263f, [xc1e81f, x4c89e7, x89c6, xe8b4feffff, x418b0424,
    x418b542404, xebd3]⟩
def enc_pad2 : Block := ⟨0x402657, [x660f1f840000000000]⟩
def enc_high : Block := ⟨0x402660, [x41890c24, x89c8, xe95fffffff]⟩
def enc_pad3 : Block := ⟨0x40266b, [x0f1f440000]⟩
def enc_bypass : Block := ⟨0x402670, [x31c0, x81fe00000040, x0f94c0, x39d0, x7507]⟩
def enc_ret : Block := ⟨0x40267f, [x89e8, x5b, x5d, x415c, xc3]⟩
def enc_abort : Block := ⟨0x402686, [xe805eaffff]⟩
def dec_entry : Block := ⟨0x401c30, [x4155, x4154, x55, x53, x4883ec08,
    xf7c6ffffffbf, x0f84aa000000]⟩
def dec_split : Block := ⟨0x401c46, [x4889fb, x8b3f, x4531ed, x8b4b04, x4889f8,
    x4889ca, x4883c101, x4829f9, xbf00000040, x29f7,
    x480fafcf, x48c1e91e, x01c1, x394b08, x410f93c5,
    x7370]⟩
def dec_low : Block := ⟨0x401c78, [x8d51ff, x895304]⟩
def dec_mask : Block := ⟨0x401c7e, [x49bc0000004000000040, xeb50]⟩
def dec_pad : Block := ⟨0x401c8a, [x660f1f440000]⟩
def dec_cross : Block := ⟨0x401c90, [x488b0b, x4c21e1, x4881f900000040, x755e]⟩
def dec_under : Block := ⟨0x401c9f, [x8b6b08, x3500000040, x81f200000040, x81f500000040, x896b08]⟩
def dec_scale : Block := ⟨0x401cb6, [x01c0, x488d7b18, xbe01000000, x8903, x8d441201,
    x894304, xe801feffff, x8b5304, x8d0468, x894308,
    x8b03]⟩
def dec_head : Block := ⟨0x401cda, [x89c6, x31d6, x78b0]⟩
def dec_normal : Block := ⟨0x401ce0, [x8b6b08, xebd1]⟩
def dec_pad2 : Block := ⟨0x401ce5, [x0f1f00]⟩
def dec_high : Block := ⟨0x401ce8, [x890b, x89c8, xeb90]⟩
def dec_pad3 : Block := ⟨0x401cee, [x6690]⟩
def dec_bypass : Block := ⟨0x401cf0, [x4531ed, x81fe00000040, x410f94c5]⟩
def dec_ret : Block := ⟨0x401cfd, [x4883c408, x4489e8, x5b, x5d, x415c,
    x415d, xc3]⟩
def emit_first : Block := ⟨0x402500, [x4154, x4c8d6718, xba01000000, x55, x89f5,
    x53, x4889fb, x4c89e7, x83f501, xe843ffffff,
    x48837b1000, x7422]⟩
def emit_pad : Block := ⟨0x402524, [x66662e0f1f840000000000, x90]⟩
def emit_loop : Block := ⟨0x402530, [xba01000000, x89ee, x4c89e7, xe821ffffff, x48836b1001,
    x75ea]⟩
def emit_ret : Block := ⟨0x402546, [x5b, x5d, x415c, xc3]⟩
def finish_body : Block := ⟨0x402690, [x53, x8b37, x4889fb, x4883471001, xc1ee1e,
    xe85dfeffff, x488d7b18, xba20000000, x31f6, x5b,
    xe9acfdffff]⟩
def check_entry : Block := ⟨0x401ba0, [x4156, x4889fa, x53, x4883ec08, x488b7720,
    x488b7f18, xe8c9f9ffff, x488d34c500000000, x482b7230, x488d46fe,
    x4883f807, x7715]⟩
def check_read : Block := ⟨0x401bcd, [x488d7a18, xe8fafeffff, x85c0, x7508]⟩
def check_ret : Block := ⟨0x401bda, [x4883c408, x5b, x415e, xc3]⟩
def get_entry : Block := ⟨0x401ad0, [x85f6, x747c]⟩
def get_setup : Block := ⟨0x401ad4, [x4156, x4989f9, x89f1, x53, x4883ec08,
    x488b3f, x498b7108, xe894faffff, x498b5118, x4c8d14c500000000,
    x8d41ff, x4c8d5c0201, x31c0, x66662e0f1f840000000000, x0f1f00]⟩
def get_head : Block := ⟨0x401b10, [x4c39d2, x733e]⟩
def get_step : Block := ⟨0x401b15, [x4889d6, x448d0400, x89d1, x4883c201, x48c1ee03,
    xf7d1, xe823ffffff, x83e107, x0fb600, x49895118,
    xd3f8, x83e001, x4401c0, x4c39da, x75cc]⟩
def get_ret : Block := ⟨0x401b44, [x4883c408, x5b, x415e, xc3]⟩
def get_pad : Block := ⟨0x401b4c, [x0f1f4000]⟩
def get_empty : Block := ⟨0x401b50, [x31c0, xc3]⟩
def put_entry : Block := ⟨0x402460, [x85d2, x0f8488000000]⟩
def put_setup : Block := ⟨0x402468, [x4156, x448d72ff, x4155, x4989fd, x4154,
    x55, x89f5, x53, x4883ec10, x488b5f18,
    x4c8d64240f, xeb3a]⟩
def put_pad : Block := ⟨0x402488, [x0f1f840000000000]⟩
def put_step : Block := ⟨0x402490, [x4c89ef, xe8e8fbffff, x4489f1, x4889c2, x89e8,
    xd3e8, x89d9, xf7d1, x83e001, x83e107,
    xd3e0, x0802, x498b4518, x488d5801, x49895d18,
    x4183ee01, x721e]⟩
def put_head : Block := ⟨0x4024c2, [xf6c307, x75c9]⟩
def put_grow : Block := ⟨0x4024c7, [x4c89e6, x4c89ef, xc644240f00, xe869ffffff, x498b5d18,
    xebb3]⟩
def put_pad2 : Block := ⟨0x4024dd, [x0f1f00]⟩
def put_ret : Block := ⟨0x4024e0, [x4883c410, x5b, x5d, x415c, x415d,
    x415e, xc3]⟩
def put_pad3 : Block := ⟨0x4024ed, [x0f1f00]⟩
def put_empty : Block := ⟨0x4024f0, [xc3]⟩
def size_body : Block := ⟨0x401580, [x4889f0, x4829f8, xc3]⟩
def index_body : Block := ⟨0x401a50, [x488d0437, xc3]⟩

def blocks : List Block := [
  enc_entry,
  enc_split,
  enc_low,
  enc_mask,
  enc_pad,
  enc_cross,
  enc_under,
  enc_scale,
  enc_head,
  enc_emit,
  enc_pad2,
  enc_high,
  enc_pad3,
  enc_bypass,
  enc_ret,
  enc_abort,
  dec_entry,
  dec_split,
  dec_low,
  dec_mask,
  dec_pad,
  dec_cross,
  dec_under,
  dec_scale,
  dec_head,
  dec_normal,
  dec_pad2,
  dec_high,
  dec_pad3,
  dec_bypass,
  dec_ret,
  emit_first,
  emit_pad,
  emit_loop,
  emit_ret,
  finish_body,
  check_entry,
  check_read,
  check_ret,
  get_entry,
  get_setup,
  get_head,
  get_step,
  get_ret,
  get_pad,
  get_empty,
  put_entry,
  put_setup,
  put_pad,
  put_step,
  put_head,
  put_grow,
  put_pad2,
  put_ret,
  put_pad3,
  put_empty,
  size_body,
  index_body]

theorem calls_placed : blocks.all (fun b => placed b.start b.ops) = true := by decide

def matchesBlock (read : Nat → Nat) (b : Block) : Prop :=
  ∀ i, i < b.bytes.length → read (b.start + i) = b.bytes[i]!

def Accepted (read : Nat → Nat) := ∀ b ∈ blocks, matchesBlock read b

/-- Byte equality for one complete basic block, including displacements. -/
def blockCheck (read : Nat → Nat) (b : Block) : Bool :=
  (List.range b.bytes.length).all fun i => read (b.start+i) == b.bytes[i]!

def validate (read : Nat → Nat) : Bool := blocks.all (blockCheck read)

theorem validate_iff (read : Nat → Nat) : validate read = true ↔ Accepted read := by
  simp [validate,blockCheck,Accepted,matchesBlock,List.all_eq_true]

theorem changed_byte {read : Nat → Nat} {b : Block} (mem : b ∈ blocks)
    {i : Nat} (h : i < b.bytes.length) (ne : read (b.start+i) ≠ b.bytes[i]!) :
    validate read = false := by
  cases e : validate read with
  | false => rfl
  | true => exact False.elim (ne ((validate_iff read).mp e b mem i h))

end MinArc.ArithmeticCoder.X86.Linked

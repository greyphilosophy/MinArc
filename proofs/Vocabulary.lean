import proofs.Abstraction
namespace MinArc.V1.Abstraction

/-- Block parameters are functions on the live machine. Byte parameters
can instead be captured by the body. No runtime code generation. -/
abbrev Template := UInt8 → Block → Block

def around (x : UInt8) (f : Block) : Block :=
  followedBy (single (.byte x)) f

theorem specialize (t : Template) (arg : UInt8) (f : Block) :
    ∃ fs : List Frame, fs.length = (t arg f).steps ∧
      ∀ seed, restore (t arg f) seed = decode (context fs (literal seed)) :=
  conservative _

theorem substitute (f g : Block) (same : f.run = g.run) (x : UInt8) :
    (around x f).run = (around x g).run := by
  simp [around, followedBy, same]

/-- A hole divides an observed expression into invariant prefix and suffix. -/
structure Pattern where
  before : Bytes
  after : Bytes

def fill (p : Pattern) (b : UInt8) := p.before ++ b :: p.after

def discover (n : Nat) (xs : Bytes) : Option (Pattern × UInt8) :=
  match xs.drop n with
  | [] => none
  | x :: rest => some (⟨xs.take n, rest⟩, x)

theorem discovered (xs : Bytes) (n : Nat) (p : Pattern) (x : UInt8)
    (h : discover n xs = some (p,x)) : fill p x = xs := by
  unfold discover at h
  split at h <;> simp at h
  next e =>
    obtain ⟨rfl, rfl⟩ := h
    simpa [fill, e] using List.take_append_drop n xs

theorem map_equivalent (f g : UInt8 → Bytes) (args : List UInt8)
    (valid : ∀ x ∈ args, f x = g x) : args.flatMap f = args.flatMap g := by
  induction args with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.flatMap_cons]
    rw [valid x (by simp), ih (by intro y h; exact valid y (by simp [h]))]

def smallest (base : Nat) (prices : List Nat) := prices.foldl min base

theorem minimum (base : Nat) (prices : List Nat) :
    smallest base prices ∈ base :: prices ∧
    ∀ p ∈ base :: prices, smallest base prices ≤ p := by
  induction prices generalizing base with
  | nil => simp [smallest]
  | cons a rest ih =>
    change smallest (min base a) rest ∈ _ ∧ ∀ p ∈ _, smallest (min base a) rest ≤ p
    obtain ⟨mem, lower⟩ := ih (min base a)
    have h := lower _ (by simp : min base a ∈ min base a :: rest)
    simp only [List.mem_cons] at *
    constructor
    · rcases mem with m | m
      · rw [m]; by_cases k : base ≤ a
        · exact .inl (by omega)
        · exact .inr (.inl (by omega))
      · exact .inr (.inr m)
    · intro p hp
      rcases hp with rfl | rfl | k
      · omega
      · omega
      · exact lower _ (.inr k)

-- MAB1 opcode 22. The codebook stores a constant or a one-hole phrase.
structure Entry where
  mode : Nat
  body : ByteArray
  deriving Inhabited

def emit (e : Entry) (x : UInt8) (out : ByteArray) : ByteArray :=
  match e.mode with
  | 1 => (out ++ e.body).push x
  | 2 => (out.push x) ++ e.body
  | _ => out ++ e.body

/-- Dispatch takes an output transformation. Each entry partially applies
the transformation to its captured bytes before the call argument arrives. -/
def dispatchStream (applyEntry : Entry → UInt8 → ByteArray → ByteArray)
    (src : ByteArray) : Option ByteArray := do
  guard (src.size ≥ 4)
  let count := src[0]!.toNat + 256 * src[1]!.toNat
  let direct := src[2]!.toNat
  let esc := src[3]!
  let tags := direct + (count-direct+255)/256
  guard (direct ≤ count && tags ≤ 255 && 4+tags ≤ src.size)
  let mut index : Array (Option Nat) := Array.replicate 256 none
  for i in [:tags] do
    let tag := src[4+i]!
    guard (tag != esc && index[tag.toNat]!.isNone)
    index := index.set! tag.toNat (some i)
  let mut pos := 4+tags
  let mut table : Array Entry := #[]
  for _ in [:count] do
    guard (pos+2 ≤ src.size)
    let mode := src[pos]!.toNat
    let n := src[pos+1]!.toNat
    pos := pos+2
    guard (mode ≤ 2 && n > 0 && pos+n ≤ src.size)
    table := table.push ⟨mode, src.extract pos (pos+n)⟩
    pos := pos+n
  let mut out := ByteArray.empty
  for _ in [:src.size-pos] do
    if pos == src.size then break
    let tag := src[pos]!
    pos := pos+1
    if tag == esc then
      guard (pos < src.size)
      out := out.push src[pos]!
      pos := pos+1
    else if let some i := index[tag.toNat]! then
      let mut slot := i
      if i ≥ direct then
        guard (pos < src.size)
        slot := direct + 256 * (i-direct) + src[pos]!.toNat
        pos := pos+1
      let e ← table[slot]?
      let mut x : UInt8 := 0
      if e.mode != 0 then
        guard (pos < src.size)
        x := src[pos]!
        pos := pos+1
      out := applyEntry e x out
    else out := out.push tag
    guard (out.size ≤ limit)
  return out

def decodeBody (data : ByteArray) : Option ByteArray :=
  if (data.extract 0 4).data == #[0,1,0,22] then dispatchStream emit (data.extract 4 data.size)
  else (unpack data).map fun x => ByteArray.mk x.toArray

def certified (data target : ByteArray) : Bool :=
  match decodeBody data with
  | none => false
  | some output => output.data == target.data

theorem exact_replay (data target : ByteArray) (h : certified data target = true) :
    ∃ output, decodeBody data = some output ∧ output.data = target.data := by
  unfold certified at h
  cases e : decodeBody data <;> simp_all

#print axioms specialize
#print axioms substitute
#print axioms discovered
#print axioms map_equivalent
#print axioms minimum
#print axioms exact_replay
end MinArc.V1.Abstraction

namespace MinArc.V1.Abstraction

/-- A concrete certificate for the bytes, relative to a supplied price list.
No assumption that a search enumerated all possible templates. -/
def accepted (data target : ByteArray) (base : Nat) (prices : List Nat) : Bool :=
  certified data target && smallest base prices == data.size + 36

theorem certificate (data target : ByteArray) (base : Nat) (prices : List Nat)
    (h : accepted data target base prices = true) :
    (∃ out, decodeBody data = some out ∧ out.data = target.data) ∧
    data.size + 36 ∈ base :: prices ∧
    ∀ cost ∈ base :: prices, data.size + 36 ≤ cost := by
  simp only [accepted, Bool.and_eq_true, beq_iff_eq] at h
  exact ⟨exact_replay _ _ h.1, by rw [← h.2]; exact minimum base prices⟩

theorem same_output (a b target : ByteArray)
    (ha : certified a target = true) (hb : certified b target = true) :
    decodeBody a = decodeBody b := by
  obtain ⟨⟨x⟩, hx, ax⟩ := exact_replay a target ha
  obtain ⟨⟨y⟩, hy, ay⟩ := exact_replay b target hb
  change x = target.data at ax
  change y = target.data at ay
  rw [hx, hy, ax, ay]

theorem capture (x : UInt8) (f : Block) (xs : Bytes) :
    restore (around x f) xs = restore f (x :: xs) := rfl

#print axioms certificate
#print axioms same_output
#print axioms capture
end MinArc.V1.Abstraction

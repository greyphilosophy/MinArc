import Std

namespace ShortestX86.Machine

-- The raw domain includes reserved, unsupported and truncated forms.
abbrev Byte := Fin 256
def Raw := { xs : List Byte // 1 ≤ xs.length ∧ xs.length ≤ 15 }

def key : List Byte → Nat → Nat
  | [], n => n
  | x::xs, n => key xs (256*n + x.val)

def unpack : Nat → Nat → Nat × List Byte
  | 0, n => (n, [])
  | k+1, n =>
    let (head, tail) := unpack k (n / 256)
    (head, tail ++ [⟨n % 256, by omega⟩])

theorem appendByte (xs : List Byte) (x : Byte) (n : Nat) :
    key (xs ++ [x]) n = 256*key xs n + x.val := by
  induction xs generalizing n with
  | nil => rfl
  | cons a xs ih => exact ih _

theorem recover (xs : List Byte) (n : Nat) :
    unpack xs.length (key xs n) = (n, xs) := by
  suffices ∀ ys : List Byte, unpack ys.reverse.length (key ys.reverse n) = (n, ys.reverse) by
    simpa using this xs.reverse
  intro ys
  induction ys with
  | nil => rfl
  | cons b ys ih =>
    rw [List.reverse_cons]
    rw [appendByte, List.length_append]
    change unpack (ys.reverse.length + 1) _ = _
    have h : (256 * key ys.reverse n + b.val) / 256 = key ys.reverse n := by omega
    have g : (256 * key ys.reverse n + b.val) % 256 = b.val := by omega
    simp only [unpack, h, g, ih]

theorem complete (xs : List Byte) (h : 1 ≤ xs.length ∧ xs.length ≤ 15) :
    ∃ r : Raw, unpack r.val.length (key r.val 1) = (1, xs) :=
  ⟨⟨xs,h⟩, recover xs 1⟩

-- The sentinel and the length together distinguish all encodings.
theorem unique (xs ys : List Byte) (hlen : xs.length = ys.length)
    (hk : key xs 1 = key ys 1) : xs = ys := by
  have h := recover xs 1
  rw [hlen, hk, recover] at h
  exact (congrArg Prod.snd h).symm

example : key [0x55] 1 = 0x155 := by decide
example : key [0x00,0x55] 1 = 0x10055 := by decide

structure Record where
  raw : Raw
  form : Option Nat

def translate (decode : Raw → Option Nat) (xs : List Raw) :=
  xs.map fun r => Record.mk r (decode r)

theorem lossless (decode : Raw → Option Nat) (xs : List Raw) :
    (translate decode xs).flatMap (fun r => r.raw.val) = xs.flatMap Subtype.val := by
  induction xs <;> simp_all [translate]

-- Architectural observations at instruction boundaries. Arithmetic flags
-- are separate from other RFLAGS bits. No exception or asynchronous trap.
abbrev Reg := Fin 16
structure State where
  gpr : Reg → BitVec 64
  mem : BitVec 64 → BitVec 8
  arith : BitVec 6
  other : BitVec 64
  ip : BitVec 64

def write32 (s : State) (r : Reg) (v : BitVec 32) :=
  {s with gpr := fun j => if j = r then v.zeroExtend 64 else s.gpr j}

def mask (s : State) (r : Reg) (flags : BitVec 6) :=
  {write32 s r ((s.gpr r).truncate 32 &&& 255) with arith := flags}

def extend (s : State) (r : Reg) :=
  write32 s r (((s.gpr r).truncate 8).zeroExtend 32)

theorem lowByte (x : BitVec 64) :
    (x.truncate 32 &&& 255) = (x.truncate 8).zeroExtend 32 := by bv_decide

-- IP denotes a logical label. Relocation is the linker's obligation.
-- A continuation through the flag killer must ignore incoming arithmetic flags.
def ignoresFlags (k : State → State) :=
  ∀ s f, k {s with arith := f} = k s

theorem rewrite (s : State) (r : Reg) (flags : BitVec 6)
    (k : State → State) (h : ignoresFlags k) :
    k (mask s r flags) = k (extend s r) := by
  unfold mask extend
  rw [lowByte]
  apply h

theorem through (step k : State → State)
    (independent : ∀ s f, ∃ g, step {s with arith := f} = {(step s) with arith := g})
    (h : ignoresFlags k) : ignoresFlags (k ∘ step) := by
  intro s f
  obtain ⟨g,hg⟩ := independent s f
  simp only [Function.comp_apply, hg]
  exact h _ g

-- MOVZX and AND both preserve memory, including all bytes outside the
-- current frame. RFLAGS bits outside the arithmetic mask also survive.
theorem frame (s : State) (r j : Reg) (h : j ≠ r) :
    (extend s r).mem = s.mem ∧ (extend s r).other = s.other ∧
    (extend s r).gpr j = s.gpr j := by
  simp [extend,write32,h]

-- Flag setters implement their output as a function of non-flag inputs.
def setter (compute : (Reg → BitVec 64) → (BitVec 64 → BitVec 8) → BitVec 6)
    (s : State) := { s with arith := compute s.gpr s.mem }

theorem kill (compute : (Reg → BitVec 64) → (BitVec 64 → BitVec 8) → BitVec 6) :
    ignoresFlags (setter compute) := by
  intro s f
  rfl

-- Little-endian stack write for PUSH r64, assuming a writable stack.
def store64 (m : BitVec 64 → BitVec 8) (p x : BitVec 64) (a : BitVec 64) :=
  if (a - p).toNat < 8 then (x >>> (8 * (a-p).toNat)).truncate 8 else m a

def push (s : State) (sp src : Reg) : State :=
  let p := s.gpr sp - 8
  { s with mem := store64 s.mem p (s.gpr src)
           gpr := fun j => if j = sp then p else s.gpr j }

theorem pushFrame (s : State) (sp src : Reg) :
    (push s sp src).gpr sp = s.gpr sp - 8 ∧
    (push s sp src).mem (s.gpr sp - 8) = (s.gpr src).truncate 8 ∧
    (push s sp src).arith = s.arith := by
  simp [push,store64]

-- Every successful verification uses the same abstract machine.
abbrev Run := List Byte → Option (List Byte)
def best (b : List Byte) : List (List Byte) → List Byte
  | [] => b
  | x::xs =>
    let y := best b xs
    if x.length < y.length then x else y

theorem member (b : List Byte) (xs : List (List Byte)) : best b xs ∈ b::xs := by
  induction xs with
  | nil => simp [best]
  | cons a xs ih =>
    simp only [best]
    split <;> simp_all
    exact ih.imp_right Or.inr

theorem minimum (b : List Byte) (xs : List (List Byte)) :
    ∀ x ∈ b::xs, (best b xs).length ≤ x.length := by
  induction xs with
  | nil => simp [best]
  | cons a xs ih =>
    intro x hx
    by_cases h : x = a
    · subst x; simp only [best]; split <;> omega
    · have hm : x ∈ b::xs := by simp_all
      have := ih x hm
      simp only [best]; split <;> omega

-- Only the cheapest image must replay. Other candidates may be invalid.
theorem certificate (run : Run) (target b : List Byte) (xs : List (List Byte))
    (ok : run (best b xs) = some target) :
    ∃ w ∈ b::xs, run w = some target ∧ ∀ x ∈ b::xs, w.length ≤ x.length :=
  ⟨best b xs,member b xs,ok,minimum b xs⟩

end ShortestX86.Machine

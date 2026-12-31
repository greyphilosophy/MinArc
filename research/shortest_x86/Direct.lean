import Std

namespace Direct

-- Long mode, no segment override. Logical IP is the common continuation
-- label after relocation. Assume ordinary readable/writable RAM, no traps.
abbrev Word := BitVec 64
abbrev Byte := BitVec 8

structure State where
  gpr : Fin 16 → Word
  memory : Word → Byte
  flags : Word

inductive Action where
  | load32 | load64 | store32 | store64
  deriving DecidableEq

structure Op where
  action : Action
  addr : Word
  deriving DecidableEq

def readLE (m : Word → Byte) (p : Word) : Nat → Word
  | 0 => 0
  | n+1 => (m p).zeroExtend 64 ||| (readLE m (p+1) n <<< 8)

def writeLE (m : Word → Byte) (p v : Word) (n : Nat) : Word → Byte :=
  fun a => if (a-p).toNat < n then (v >>> (8*(a-p).toNat)).truncate 8 else m a

def run (o : Op) (s : State) : State :=
  match o.action with
  | .load32 => { s with gpr := fun r => if r = 0 then readLE s.memory o.addr 4 else s.gpr r }
  | .load64 => { s with gpr := fun r => if r = 0 then readLE s.memory o.addr 8 else s.gpr r }
  | .store32 => { s with memory := writeLE s.memory o.addr (s.gpr 0) 4 }
  | .store64 => { s with memory := writeLE s.memory o.addr (s.gpr 0) 8 }

def little : List Byte → Word
  | [] => 0
  | x::xs => x.zeroExtend 64 ||| (little xs <<< 8)

-- A1/A3 moffs64 with either default dword or REX.W qword width.
def absolute (bs : List Byte) : Option Op := do
  let (wide,b) := if bs.head? = some 0x48 then (true,bs.tail) else (false,bs)
  guard (b.length = 9)
  let op ← b.head?
  guard (op = 0xa1 ∨ op = 0xa3)
  let load := op == 0xa1
  let act := if load then (if wide then Action.load64 else .load32)
             else (if wide then Action.store64 else .store32)
  return ⟨act,little b.tail⟩

-- 8B/89 with ModRM 00 000 101. The displacement is relative to next IP.
def relative (bs : List Byte) (ip : Word) : Option Op := do
  let (wide,b) := if bs.head? = some 0x48 then (true,bs.tail) else (false,bs)
  guard (b.length = 6 ∧ b[1]? = some 5)
  let op ← b.head?
  guard (op = 0x8b ∨ op = 0x89)
  let act := if op == 0x8b then (if wide then Action.load64 else .load32)
             else (if wide then Action.store64 else .store32)
  let d := ((little (b.drop 2)).truncate 32).signExtend 64
  return ⟨act, ip + BitVec.ofNat 64 bs.length + d⟩

def certified (a b : List Byte) (ip : Word) : Bool :=
  decide (b.length < a.length ∧ (absolute a).isSome ∧ absolute a = relative b ip)

theorem sound (a b : List Byte) (ip : Word) (ok : certified a b ip = true) :
    b.length < a.length ∧ ∃ x y, absolute a = some x ∧ relative b ip = some y ∧
    ∀ s, run x s = run y s := by
  simp only [certified, decide_eq_true_eq] at ok
  obtain ⟨h,valid,eq⟩ := ok
  cases hx : absolute a with
  | none => simp [hx] at valid
  | some x => exact ⟨h,x,x,rfl,eq.symm.trans hx,fun _ => rfl⟩

-- Group edits into straight-line sequences with arbitrary common code
-- between sites. The common code must see the same logical addresses.
structure Site where
  before : List Byte
  after : List Byte
  nextStart : Word
  rest : State → State

def step (short : Bool) (p : Site) (s : State) : Option State :=
  let op := if short then relative p.after p.nextStart else absolute p.before
  op.map fun o => p.rest (run o s)

def sequence (short : Bool) : List Site → State → Option State
  | [], s => some s
  | p::ps, s => (step short p s).bind (sequence short ps)

theorem equivalent (ps : List Site)
    (ok : ∀ p ∈ ps, certified p.before p.after p.nextStart = true) (s : State) :
    sequence true ps s = sequence false ps s ∧
      (ps.map (fun p => p.after.length)).sum + ps.length ≤
        (ps.map (fun p => p.before.length)).sum := by
  induction ps generalizing s with
  | nil => simp [sequence]
  | cons p ps ih =>
    obtain ⟨smaller,x,y,hx,hy,eq⟩ := sound _ _ _ (ok p (by simp))
    have tail := ih (fun z hz => ok z (by simp [hz])) (p.rest (run x s))
    constructor
    · simp only [sequence, step, if_true, Bool.false_eq_true, if_false, hx, hy,
        Option.map_some, Option.bind_some]
      change sequence true ps (p.rest (run y s)) = sequence false ps (p.rest (run x s))
      rw [← eq s]
      exact tail.1
    · simp only [List.map_cons,List.sum_cons,List.length_cons]
      omega

example : certified [0xa1,0,0,0,0,0,0,0,0] [0x8b,5,250,255,255,255] 0 := by decide
example : certified [0xa1,0,0,0,0,0,0,0,0] [0x89,5,250,255,255,255] 0 = false := by decide
end Direct

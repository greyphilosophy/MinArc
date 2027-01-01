import Std
namespace Relabel

-- A decoder returns observable counts and history labels, discarding the
-- encoder's choice of arithmetic contexts. The reader is a common fixed cost.
def feasible {A : Type} (decode : ByteArray → Option A) (target : A)
    (p : ByteArray) := decode p = some target

def optimal {A : Type} (decode : ByteArray → Option A) (target : A)
    (reader : Nat) (p : ByteArray) :=
  feasible decode target p ∧ ∀ q, feasible decode target q →
    reader + p.size ≤ reader + q.size

theorem escape {A : Type} (decode : ByteArray → Option A) (p q : ByteArray)
    (target : A) (reader : Nat)
    (same : decode q = decode p) (short : q.size < p.size) :
    ¬ optimal decode target reader p := by
  rintro ⟨hp, least⟩
  have hq : feasible decode target q := same.trans hp
  exact (Nat.not_le_of_lt (Nat.add_lt_add_left short reader)) (least q hq)

-- The history quotient uses only the decoded labels. It never consults
-- the family used to entropy-code a row.
structure Model where
  counts : Array Nat
  labels : Array Nat
  deriving DecidableEq

def key (m : Model) (h : Nat) :=
  (m.labels[h]?, fun x : Fin 256 => m.labels[256*(h%256)+x.val]?)

theorem preserves (m n : Model) (h : m = n) (history : Nat) (x : Fin 256) :
    m.counts = n.counts ∧ key m history = key n history ∧
    key m (256*(history%256)+x.val) = key n (256*(history%256)+x.val) := by
  subst n
  exact ⟨rfl,rfl,rfl⟩
end Relabel

namespace Relabel

def unhex (s : String) : ByteArray := Id.run do
  let mut out := ByteArray.empty
  let mut n := 0
  let mut first := true
  for ch in s.toList do
    let x := ch.toNat
    n := n*16 + (if x < 58 then x-48 else x-87)
    if !first then
      out := out.push n.toUInt8
      n := 0
    first := !first
  return out

structure Stream where
  src : ByteArray
  pos : Nat := 4
  lo : Nat := 0
  hi : Nat := 4294967295
  code : Nat
  freq : Array Nat := Array.replicate 65536 0

abbrev ReadM := StateT Stream Option

def bit (key : Nat) : ReadM Nat := fun st => do
  let ⟨src,pos,lo,hi,code,freq⟩ := st
  let pair ← freq[key]?
  let a := pair / 128
  let b := pair % 128
  let p := 1 + 65534*(2*b+1)/(2*(a+b)+2)
  let cut := lo + (hi-lo)*p/65536
  let x := if code ≤ cut then 1 else 0
  let mut l := if x == 1 then lo else cut+1
  let mut h := if x == 1 then cut else hi
  let mut v := code
  let mut j := pos
  for _ in [:4] do
    if l / 16777216 != h / 16777216 then break
    let byte ← src[j]?
    l := l*256%4294967296
    h := h*256%4294967296+255
    v := v*256%4294967296+byte.toNat
    j := j+1
  let d := if a+b ≥ 63 then 2 else 1
  let f := (a+1-x)/d*128 + (b+x)/d
  return (x, ⟨src,j,l,h,v,freq.set! key f⟩)

def number (ctx : Nat) : ReadM (Nat × Nat) := do
  for k in [:24] do
    if (← bit (ctx+k)) == 0 then
      let mut v := 1
      for j in [:k] do
        v := 2*v + (← bit (ctx+32+(k-1-j)))
      return (v,k+1)
  failure

def rows : ReadM (Array Nat) := do
  let mut totals := Array.replicate 4096 0
  let mut visits := Array.replicate 4096 0
  let mut out := #[]
  for _ in [:934] do
    let mut r := 1
    for _ in [:4] do
      r := 2*r + (← bit (56000+r))
    for j in [:256] do
      let i := 256*(r-16)+j
      if (← bit (32000+i)) == 0 then
        out := out.push 0
      else
        let t := totals[i]!
        let v := visits[i]!
        let (n,k) ← number (64*(t/v))
        totals := totals.set! i (t+k)
        visits := visits.set! i (v+1)
        out := out.push n
  return out

def tree : ReadM (Array Nat) := do
  let mut todo := [(0,1,0)]
  let mut out := Array.replicate 65536 0
  let mut fresh := 0
  for _ in [:131071] do
    let (first,stride,depth)::rest := todo | break
    todo := rest
    let split ← if stride < 65536 then bit (55000+depth) else pure 0
    if split == 1 then
      todo := (first,2*stride,depth+1)::(first+stride,2*stride,depth+1)::todo
    else
      let mut label := fresh
      if (← bit (55100+depth)) == 1 then
        fresh := fresh+1
      else
        label := (← number 55200).1-1
      if label ≥ 934 then failure
      for j in [:65536/stride] do
        out := out.set! (first+j*stride) label
  if !todo.isEmpty then failure
  return out

def decode (src : ByteArray) : Option Model := do
  let mut code := 0
  for i in [:4] do
    code := 256*code+(← src[i]?).toNat
  let (counts,s) ← rows.run {src,code}
  let (labels,t) ← tree.run s
  if t.pos != src.size then failure
  return ⟨counts,labels⟩

end Relabel

namespace Relabel
def check (p q : ByteArray) : Bool :=
  match decode p, decode q with
  | some a, some b => decide (a = b) && decide (a.counts.size = 239104) &&
      decide (a.labels.size = 65536)
  | _, _ => false

theorem sound (p q : ByteArray) (h : check p q = true) :
    (decode p).isSome = true ∧ decode q = decode p := by
  unfold check at h
  cases hp : decode p <;> cases hq : decode q <;> simp [hp,hq] at h ⊢
  exact h.1.1.symm

theorem cheaper (p q : ByteArray) (valid : check p q = true) (lt : q.size < p.size) :
    ∃ m, feasible decode m p ∧ feasible decode m q ∧
      ∀ reader, ¬ optimal decode m reader p := by
  obtain ⟨ok,eq⟩ := sound _ _ valid
  cases h : decode p with
  | none => simp [h] at ok
  | some m =>
    exact ⟨m,h,eq.trans h,fun reader => escape decode p q m reader eq lt⟩

-- Invert a symbol after encoder renormalization and before byte refill.
theorem rans (s a f : Nat) (pos : 0 < f) (bound : a + f ≤ 16777216) :
    let z := s / f * 16777216 + (s % f + a)
    a ≤ z % 16777216 ∧ z % 16777216 < a+f ∧
    z / 16777216 * f + z % 16777216 - a = s := by
  have small := Nat.mod_lt s pos
  have rem := Nat.mod_eq_of_lt (show s % f + a < 16777216 by omega)
  have div := Nat.div_eq_of_lt (show s % f + a < 16777216 by omega)
  have eq := Nat.div_add_mod s f
  rw [Nat.mul_comm f] at eq
  dsimp only
  rw [Nat.add_comm (s / f * 16777216), Nat.add_mul_mod_self_right,
      Nat.add_mul_div_right _ _ (by decide), rem, div, Nat.zero_add]
  omega
end Relabel

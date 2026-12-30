import Std
namespace Compact

-- The masks are 21, 11 and 19. Bits above the low five are immaterial.
def pack (a b c : Bool) := a.toNat + 2*b.toNat + 4*c.toNat
def direct (a b c d e : Bool) := pack (a ^^ c ^^ e) (a ^^ b ^^ d) (a ^^ b ^^ e)
def factor (a b c d e : Bool) :=
  let w := a ^^ e
  let v := a ^^ b
  pack (w ^^ c) (v ^^ d) (w ^^ b)

theorem key (a b c d e : Bool) :
    direct a b c d e = factor a b c d e ∧ factor a b c d e < 8 := by
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> decide

-- x86 TEST sets PF on even low-byte parity. SETPO reads its negation.
def testSetpo (x y z : Bool) := !(!(x ^^ y ^^ z))
theorem assembly (a b c d e : Bool) :
    pack (testSetpo a c e) (testSetpo a b d) (testSetpo a b e) = direct a b c d e := by
  simp [testSetpo,direct]

-- The existing Errors learner keeps the low byte after each update.
def update (h : Nat) (bit : Bool) := (2*h+bit.toNat)%256
theorem reuse (h : Nat) (bit : Bool) :
    update h bit % 32 = (2*(h%32)+bit.toNat)%32 := by
  unfold update
  omega

def slot (pool : Bool) (side bucket plane k : Nat) :=
  (((if pool then 0 else side)*16+bucket)*8+plane)*8+k
theorem shared (s b p k : Nat) (hb : b < 16) (hp : p < 8) (hk : k < 8) :
    slot true s b p k = slot false 0 b p k ∧ slot true s b p k < 1024 := by
  simp [slot]
  omega

-- A schedule cannot affect a correction trained on a reference forecast.
def train {S : Type} (f : S → Bool → S) (s : S) (x : Nat × Bool) := f s x.2

theorem projection {S : Type} (f : S → Bool → S) (s : S) (a : List (Nat × Bool)) :
    a.foldl (train f) s = (a.map Prod.snd).foldl f s := by
  induction a generalizing s with
  | nil => rfl
  | cons x xs ih => exact ih (f s x.2)

theorem reference {S : Type} (f : S → Bool → S) (s : S)
    (a b : List (Nat × Bool)) (h : a.map Prod.snd = b.map Prod.snd) :
    a.foldl (train f) s = b.foldl (train f) s := by rw [projection, projection, h]

inductive Pick where | a | b | c | d deriving DecidableEq
structure Row where
  a : Nat
  b : Nat
  c : Nat
  d : Nat
  first : Nat

def Row.get (r : Row) : Option Pick → Nat
  | some .a => r.a
  | some .b => r.b
  | some .c => r.c
  | some .d => r.d
  | none => r.first

def tag (p : Option Pick) (j : Pick) :=
  if p = none then 2 else if p = some j then 1 else 3

def optionCost (r t : Row) (p : Option Pick) (j : Pick) :=
  tag p j + r.get (some j) + t.get (some j)

def best (r t : Row) (p : Option Pick) :=
  let g := optionCost r t p
  min (min (g .a) (g .b)) (min (g .c) (g .d))

def step (r t : Row) : Row :=
  ⟨best r t (some .a), best r t (some .b), best r t (some .c),
    best r t (some .d), best r t none⟩

def zero : Row := ⟨0,0,0,0,0⟩

theorem getStep (r t : Row) (p : Option Pick) :
    (step r t).get p = best r t p := by
  cases p with
  | none => rfl
  | some j => cases j <;> rfl

-- A supplied schedule gives an upper bound. This is the matching lower bound.
inductive Cost : List Row → Option Pick → Nat → Prop
  | nil (p) : Cost [] p 0
  | cons {rs j n} (r p) : Cost rs (some j) n →
      Cost (r::rs) p (tag p j + r.get (some j) + n)

theorem lower {rs p n} (c : Cost rs p n) : (rs.foldr step zero).get p ≤ n := by
  induction c with
  | nil p => cases p with
    | none => exact Nat.le_refl _
    | some j => cases j <;> exact Nat.le_refl _
  | @cons rs j n r p _ ih =>
    rw [List.foldr_cons,getStep]
    have h : best r (rs.foldr step zero) p ≤ optionCost r (rs.foldr step zero) p j := by
      cases j <;> unfold best <;> dsimp only <;> omega
    exact Nat.le_trans h (Nat.add_le_add_left ih _)

theorem attainable (rs : List Row) (p : Option Pick) :
    Cost rs p ((rs.foldr step zero).get p) := by
  induction rs generalizing p with
  | nil =>
    cases p with
    | none => exact .nil _
    | some j => cases j <;> exact .nil _
  | cons r rs ih =>
    rw [List.foldr_cons,getStep]
    have h (j : Pick) : Cost (r::rs) p (optionCost r (rs.foldr step zero) p j) :=
      .cons r p (ih (some j))
    have m (a b : Nat) (x : Cost (r::rs) p a) (y : Cost (r::rs) p b) :
        Cost (r::rs) p (min a b) := by
      by_cases e : a ≤ b
      · rwa [Nat.min_eq_left e]
      · rwa [Nat.min_eq_right (by omega : b ≤ a)]
    exact m _ _ (m _ _ (h .a) (h .b)) (m _ _ (h .c) (h .d))

def price (bits reader config : Nat) := (bits + 39)/8 + reader + config
theorem monotone {a b : Nat} (h : a ≤ b) (r c : Nat) : price a r c ≤ price b r c := by
  unfold price
  omega

def read32 (x : ByteArray) (i : Nat) : Nat :=
  x[i]!.toNat + 256*x[i+1]!.toNat + 65536*x[i+2]!.toNat + 16777216*x[i+3]!.toNat

def compute (x : ByteArray) : Nat := Id.run do
  let mut rows := []
  for j in [:x.size/16] do
    let i := x.size-16*(j+1)
    let r : Row := ⟨read32 x i,read32 x (i+4),read32 x (i+8),read32 x (i+12),0⟩
    rows := r :: rows
  return (rows.foldr step zero).first

end Compact
open Compact

def main : IO Unit := do
  for m in [:4] do
    for g in [:5] do
      let id := toString m ++ toString g
      let b ← IO.FS.readBinFile ("c" ++ id)
      if b.size == 0 || b.size%16 != 0 then throw (IO.userError "bad cost file")
      IO.println s!"{id} {compute b} {b.size/16}"

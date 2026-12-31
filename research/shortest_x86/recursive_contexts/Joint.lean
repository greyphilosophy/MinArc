import Std

namespace Shtuka
-- A node holds a representation. The shared engine may be invoked at
-- any node, including on the executable produced by an earlier call.
structure Engine (X Op : Type) where
  pack : Op → X → X
  unpack : Op → X → X
  inverse : ∀ o x, unpack o (pack o x) = x

variable {X Op : Type} (e : Engine X Op)

def build (x : X) : List Op → X
  | [] => x
  | a :: p => build (e.pack a x) p

def undo : List Op → X → X
  | [], y => y
  | a :: p, y => e.unpack a (undo p y)

theorem reversible (x : X) (p : List Op) : undo e p (build e x p) = x := by
  induction p generalizing x with
  | nil => rfl
  | cons a p ih => simp [build, undo, ih, e.inverse]

theorem appendBuild (x : X) (p q : List Op) :
    build e x (p ++ q) = build e (build e x p) q := by
  induction p generalizing x with
  | nil => rfl
  | cons a p ih => simp [build, ih]

theorem rebranch (x : X) (stem old newPath : List Op) :
    build e (undo e old (build e x (stem ++ old))) newPath =
      build e x (stem ++ newPath) := by
  rw [appendBuild, reversible, appendBuild]

-- Stops are always included. No decrease in intermediate price is assumed.
def paths (ops : List Op) : Nat → List (List Op)
  | 0 => [[]]
  | d+1 => [] :: ops.flatMap fun a => (paths ops d).map (a :: ·)

theorem complete (ops : List Op) (p : List Op) (d : Nat) :
    p ∈ paths ops d ↔ p.length ≤ d ∧ ∀ a ∈ p, a ∈ ops := by
  induction d generalizing p with
  | zero => cases p <;> simp [paths]
  | succ d ih =>
    cases p with
    | nil => simp [paths]
    | cons a p =>
      simp [paths, ih]
      exact and_left_comm

theorem monotone (ops : List Op) (d : Nat) (p : List Op)
    (h : p ∈ paths ops d) : p ∈ paths ops (d+1) := by
  rw [complete] at *
  exact ⟨Nat.le.step h.1, h.2⟩

def minimumAt (ops : List Op) (d : Nat) (cost : List Op → Nat) (w : List Op) :=
  w ∈ paths ops d ∧ ∀ p ∈ paths ops d, cost w ≤ cost p

theorem deeper (ops : List Op) (d : Nat) (cost : List Op → Nat) (u v : List Op)
    (h : minimumAt ops d cost u) (k : minimumAt ops (d+1) cost v) :
    cost v ≤ cost u := k.2 _ (monotone ops d u h.1)

end Shtuka

namespace Shtuka
variable {X Op : Type}
-- A walk may change its mind any number of times. Its stack, rather
-- than elapsed steps, is bounded. Each descent uses the same engine.
inductive Walk (e : Engine X Op) (ops : List Op) (d : Nat) (root : X) :
    List Op → X → Prop
  | initial : Walk e ops d root [] root
  | down {p y a} : Walk e ops d root p y → a ∈ ops → p.length < d →
      Walk e ops d root (p ++ [a]) (e.pack a y)
  | up {p y a} : Walk e ops d root (p ++ [a]) y →
      Walk e ops d root p (e.unpack a y)

theorem normal {e : Engine X Op} {ops : List Op} {d : Nat} {x y : X}
    {p : List Op} (h : Walk e ops d x p y) :
    y = build e x p ∧ p ∈ paths ops d := by
  induction h with
  | initial => simp [build, complete]
  | @down p y a _ ha hd ih =>
    constructor
    · rw [ih.1, appendBuild]
      rfl
    · have hp := ((complete ops p d).mp ih.2).2
      rw [complete]
      constructor
      · simpa using hd
      · intro b hb
        rcases List.mem_append.mp hb with h | h
        · exact hp b h
        · simp at h
          exact h.symm ▸ ha
  | @up p y a _ ih =>
    constructor
    · rw [ih.1, appendBuild]
      exact e.inverse a _
    · obtain ⟨hlen, hm⟩ := (complete ops (p ++ [a]) d).mp ih.2
      apply (complete ops p d).mpr
      simp at hlen
      exact ⟨by omega, fun b hb => hm b (List.mem_append.mpr (.inl hb))⟩

theorem walkMinimum {e : Engine X Op} {ops : List Op} {d : Nat}
    {x y : X} {p w : List Op} {cost : List Op → Nat}
    (best : minimumAt ops d cost w) (h : Walk e ops d x p y) :
    cost w ≤ cost p ∧ undo e p y = x := by
  obtain ⟨hy, hp⟩ := normal h
  exact ⟨best.2 p hp, hy.symm ▸ reversible e x p⟩
end Shtuka

namespace Stream
inductive Source where | confidence | order | olderHistory
inductive Low where | errors | history
structure Context where
  hi : Source
  lo : Low
structure Past where
  confidence : Nat
  order : Nat
  errors : Nat
  history : Nat

def key (c : Context) (s : Past) : Nat :=
  let h := match c.hi with
    | .confidence => s.confidence
    | .order => s.order
    | .olderHistory => s.history / 256
  let l := match c.lo with
    | .errors => s.errors
    | .history => s.history
  15872 + (h % 16)*32 + l%32

theorem keyRange (c : Context) (s : Past) : 15872 ≤ key c s ∧ key c s < 16384 := by
  unfold key
  dsimp
  omega

-- The target is absent until the observation update.
def learn (s : Past) (guess actual : Bool) : Past :=
  { s with errors := 2*s.errors + (guess != actual).toNat,
           history := 2*s.history + actual.toNat }
def step (c : Context) (s : Past) (guess actual : Bool) :=
  (key c s, learn s guess actual)
theorem causal (c : Context) (s : Past) (g a b : Bool) :
    (step c s g a).1 = (step c s g b).1 := rfl

inductive Edit where
  | drop (slot : Fin 18)
  | replace (slot : Fin 18) (expr : Context)
def engine : Shtuka.Engine (List Edit) Edit where
  pack := List.cons
  unpack := fun _ s => s.tail
  inverse := by intros; rfl
theorem changeBranch (x stem old fresh : List Edit) :
    Shtuka.build engine (Shtuka.undo engine old (Shtuka.build engine x (stem ++ old))) fresh =
      Shtuka.build engine x (stem ++ fresh) :=
  Shtuka.rebranch engine x stem old fresh
-- Bitwise decisions use an inclusive range. The portable encoder multiplies
-- first, the decoder splits span at the 13-bit boundary.
theorem cutSame (span w : Nat) :
    span*w/8192 = span/8192*w + (span%8192*w)/8192 := by
  have h : span*w = span%8192*w + 8192*(span/8192*w) := by
    rw [← Nat.mul_assoc, ← Nat.add_mul, Nat.mod_add_div]
  rw [h, Nat.add_mul_div_left _ _ (by decide : 0 < 8192), Nat.add_comm]
theorem properCut (span p : Nat) (hs : 0 < span) (hp : p < 4096) :
    span*(2*p+1)/8192 < span := by
  apply (Nat.div_lt_iff_lt_mul (by decide : 0 < 8192)).mpr
  exact Nat.mul_lt_mul_of_pos_left (by omega) hs

structure Price where
  main : Nat
  packed : Nat
deriving DecidableEq
def total (r : Price) := r.main + r.packed + 37781 + 5702 + 18275 + 1094

def grammar : List Context :=
  [Source.confidence, .order, .olderHistory].flatMap fun h =>
    [Low.errors, .history].map fun l => ⟨h,l⟩
theorem exhaustive (c : Context) : c ∈ grammar := by
  obtain ⟨h,l⟩ := c
  cases h <;> cases l <;> simp [grammar]
theorem winnerIndex (s : Past) :
    key ⟨.olderHistory,.history⟩ s = 15872 + s.history / 256 % 16 * 32 + s.history % 32 := rfl

-- A rule receives the outcome only when updating after a prediction.
inductive Rate where
  | fixed (eighths : Fin 11)
  | discount (onCorrect : Bool)
def scale (rule : Rate) (correct : Bool) : Nat :=
  match rule with
  | .fixed n => n.val
  | .discount c => if c == correct then 6 else 8
def admitted : List Rate :=
  [.fixed 8,.fixed 6,.fixed 7,.fixed 9,.fixed 10,.discount true,.discount false]
theorem rangeScale (r : Rate) (hr : r ∈ admitted) (c : Bool) :
    6 ≤ scale r c ∧ scale r c ≤ 10 := by
  simp [admitted] at hr
  rcases hr with h|h|h|h|h|h|h <;> subst r <;> cases c <;> decide

structure Policy where
  distance : Nat
  split : Nat
  rule : Rate
def bank (p : Policy) (h : Nat) :=
  15872 + (h / 2^p.distance % 2^(9-p.split))*2^p.split + h % 2^p.split
theorem inBank (p : Policy) (h : Nat) (hs : p.split ≤ 9) :
    15872 ≤ bank p h ∧ bank p h < 16384 := by
  have a := Nat.mod_lt (h / 2^p.distance) (Nat.two_pow_pos (9-p.split))
  have b := Nat.mod_lt h (Nat.two_pow_pos p.split)
  have e : 2^(9-p.split) * 2^p.split = 512 := by
    rw [← Nat.pow_add, Nat.sub_add_cancel hs]
  have bound := Nat.mul_le_mul_right (2^p.split) a
  rw [Nat.succ_mul, e] at bound
  unfold bank
  omega

def revisions : Shtuka.Engine (List Policy) Policy where
  pack := List.cons
  unpack := fun _ s => s.tail
  inverse := by intros; rfl
theorem switchPolicy (x stem old fresh : List Policy) :
    Shtuka.build revisions (Shtuka.undo revisions old (Shtuka.build revisions x (stem ++ old))) fresh =
      Shtuka.build revisions x (stem ++ fresh) :=
  Shtuka.rebranch revisions x stem old fresh
def descend (next : Policy → Policy) : Nat → Policy → List Policy
  | 0, p => [p]
  | n+1,p => p :: descend next n (next p)
theorem depth (next : Policy → Policy) (fuel : Nat) (p : Policy) :
    (descend next fuel p).length = fuel+1 := by
  induction fuel generalizing p with
  | zero => rfl
  | succ n ih => simp [descend, ih]

structure Row where
  d : Nat
  b : Nat
  r : Nat
  price : Price
deriving DecidableEq
def measured : List Row := [
⟨6,5,0,⟨497093,12935⟩⟩,
⟨8,5,0,⟨497061,12951⟩⟩,
⟨12,5,0,⟨497071,12933⟩⟩,
⟨16,5,0,⟨497056,12933⟩⟩,
⟨24,5,0,⟨497077,12933⟩⟩,
⟨16,2,0,⟨497061,12936⟩⟩,
⟨16,3,0,⟨497056,12933⟩⟩,
⟨16,4,0,⟨497051,12934⟩⟩,
⟨16,6,0,⟨497075,12932⟩⟩,
⟨16,4,1,⟨497124,12927⟩⟩,
⟨16,4,2,⟨497079,12934⟩⟩,
⟨16,4,3,⟨497040,12930⟩⟩,
⟨16,4,4,⟨497041,12929⟩⟩,
⟨16,4,5,⟨503688,12945⟩⟩,
⟨16,4,6,⟨503225,12945⟩⟩,
⟨4,4,3,⟨497096,12928⟩⟩,
⟨7,4,3,⟨497049,12931⟩⟩,
⟨9,4,3,⟨497055,12933⟩⟩,
⟨10,4,3,⟨497056,12934⟩⟩,
⟨14,4,3,⟨497045,12929⟩⟩,
⟨20,4,3,⟨497064,12935⟩⟩]

def selected : Row := ⟨16,4,3,⟨497040,12930⟩⟩
def valid (x : Row) := decide (2 ≤ x.b ∧ x.b ≤ 6 ∧ x.b ≤ x.d ∧ x.d+ (9-x.b) ≤ 32 ∧ x.r < 7)
set_option maxHeartbeats 2000000
theorem checked : measured.length = 21 ∧ measured.all valid = true ∧
    selected ∈ measured ∧ total selected.price = 572822 := by decide
theorem minimum (x : Row) (h : x ∈ measured) :
    total selected.price ≤ total x.price := by
  have a : measured.all (fun y => decide (total selected.price ≤ total y.price)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp a x h)
#print axioms minimum
#print axioms checked
#print axioms inBank
#print axioms rangeScale
#print axioms depth
#print axioms switchPolicy
end Stream

namespace Stream
structure Build where
  model : Row
  loader : Nat
deriving DecidableEq
def size (b : Build) := b.model.price.main + b.model.price.packed + 37781 + 5702 + 18275 + b.loader
def builds : List Build := [
⟨⟨6,5,0,⟨497093,12935⟩⟩,1094⟩,
⟨⟨8,5,0,⟨497061,12951⟩⟩,1094⟩,
⟨⟨12,5,0,⟨497071,12933⟩⟩,1094⟩,
⟨⟨16,5,0,⟨497056,12933⟩⟩,1094⟩,
⟨⟨24,5,0,⟨497077,12933⟩⟩,1094⟩,
⟨⟨16,2,0,⟨497061,12936⟩⟩,1094⟩,
⟨⟨16,3,0,⟨497056,12933⟩⟩,1094⟩,
⟨⟨16,4,0,⟨497051,12934⟩⟩,1094⟩,
⟨⟨16,6,0,⟨497075,12932⟩⟩,1094⟩,
⟨⟨16,4,1,⟨497124,12927⟩⟩,1094⟩,
⟨⟨16,4,2,⟨497079,12934⟩⟩,1094⟩,
⟨⟨16,4,3,⟨497040,12930⟩⟩,1094⟩,
⟨⟨16,4,4,⟨497041,12929⟩⟩,1094⟩,
⟨⟨16,4,5,⟨503688,12945⟩⟩,1094⟩,
⟨⟨16,4,6,⟨503225,12945⟩⟩,1094⟩,
⟨⟨4,4,3,⟨497096,12928⟩⟩,1094⟩,
⟨⟨7,4,3,⟨497049,12931⟩⟩,1094⟩,
⟨⟨9,4,3,⟨497055,12933⟩⟩,1094⟩,
⟨⟨10,4,3,⟨497056,12934⟩⟩,1094⟩,
⟨⟨14,4,3,⟨497045,12929⟩⟩,1094⟩,
⟨⟨20,4,3,⟨497064,12935⟩⟩,1094⟩,
⟨⟨16,4,3,⟨497040,12930⟩⟩,1091⟩,
⟨⟨16,4,3,⟨497040,12917⟩⟩,1086⟩,
⟨⟨16,4,4,⟨497041,12929⟩⟩,1091⟩,
⟨⟨16,4,4,⟨497041,12917⟩⟩,1086⟩,
⟨⟨14,4,3,⟨497045,12929⟩⟩,1091⟩,
⟨⟨14,4,3,⟨497045,12916⟩⟩,1086⟩,
⟨⟨7,4,3,⟨497049,12931⟩⟩,1091⟩,
⟨⟨7,4,3,⟨497049,12919⟩⟩,1086⟩,
⟨⟨16,4,0,⟨497051,12934⟩⟩,1091⟩,
⟨⟨16,4,0,⟨497051,12924⟩⟩,1086⟩,
⟨⟨9,4,3,⟨497055,12933⟩⟩,1091⟩,
⟨⟨9,4,3,⟨497055,12922⟩⟩,1086⟩,
⟨⟨16,5,0,⟨497056,12933⟩⟩,1091⟩,
⟨⟨16,5,0,⟨497056,12925⟩⟩,1086⟩,
⟨⟨16,3,0,⟨497056,12933⟩⟩,1091⟩,
⟨⟨16,3,0,⟨497056,12923⟩⟩,1086⟩,
⟨⟨10,4,3,⟨497056,12934⟩⟩,1091⟩,
⟨⟨10,4,3,⟨497056,12924⟩⟩,1086⟩,
⟨⟨16,2,0,⟨497061,12936⟩⟩,1091⟩,
⟨⟨16,2,0,⟨497061,12925⟩⟩,1086⟩,
⟨⟨20,4,3,⟨497064,12935⟩⟩,1091⟩,
⟨⟨20,4,3,⟨497064,12925⟩⟩,1086⟩,
⟨⟨12,5,0,⟨497071,12933⟩⟩,1091⟩,
⟨⟨12,5,0,⟨497071,12924⟩⟩,1086⟩,
⟨⟨16,6,0,⟨497075,12932⟩⟩,1091⟩,
⟨⟨16,6,0,⟨497075,12922⟩⟩,1086⟩,
⟨⟨24,5,0,⟨497077,12933⟩⟩,1091⟩,
⟨⟨24,5,0,⟨497077,12925⟩⟩,1086⟩,
⟨⟨8,5,0,⟨497061,12951⟩⟩,1091⟩,
⟨⟨8,5,0,⟨497061,12946⟩⟩,1086⟩,
⟨⟨16,4,2,⟨497079,12934⟩⟩,1091⟩,
⟨⟨16,4,2,⟨497079,12923⟩⟩,1086⟩,
⟨⟨4,4,3,⟨497096,12928⟩⟩,1091⟩,
⟨⟨4,4,3,⟨497096,12924⟩⟩,1086⟩,
⟨⟨6,5,0,⟨497093,12935⟩⟩,1091⟩,
⟨⟨6,5,0,⟨497093,12930⟩⟩,1086⟩,
⟨⟨16,4,1,⟨497124,12927⟩⟩,1091⟩,
⟨⟨16,4,1,⟨497124,12923⟩⟩,1086⟩,
⟨⟨16,4,6,⟨503225,12945⟩⟩,1091⟩,
⟨⟨16,4,6,⟨503225,12939⟩⟩,1086⟩,
⟨⟨16,4,5,⟨503688,12945⟩⟩,1091⟩,
⟨⟨16,4,5,⟨503688,12938⟩⟩,1086⟩]

def finalBuild : Build := ⟨⟨16,4,3,⟨497040,12917⟩⟩,1086⟩
theorem membership : builds.length = 63 ∧ finalBuild ∈ builds ∧ size finalBuild = 572801 := by decide
theorem bestBuild (v : Build) (hv : v ∈ builds) :
    size finalBuild ≤ size v := by
  have h : builds.all (fun x => decide (size finalBuild ≤ size x)) = true := by decide
  exact of_decide_eq_true (List.all_eq_true.mp h v hv)
#print axioms membership
#print axioms bestBuild
end Stream

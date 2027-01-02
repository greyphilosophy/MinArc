import Inheritance

namespace Selective

inductive Policy where
  | single_keep | harm | majority | soft | window
  deriving DecidableEq, Repr

-- Finite signed evidence values model the decision after computing
-- the scores. The arithmetic below is exact, not an IEEE-754 simulation.
abbrev Score := Fin 16 → Int
def votes (s : Score) := ((List.finRange 16).filter fun i => s i < 0).length

def boundary (p : Policy) (prev file ticks : Nat) : Bool :=
  prev != file || (p == .window && ticks == 65536)

def enabled (p : Policy) (s : Score) : Bool :=
  match p with
  | .single_keep => false
  | .harm | .soft => true
  | .majority | .window => decide (8 < votes s)

-- Retention in halves, before forecasting the first bit of the next region.
def retain (p : Policy) (s : Score) (i : Fin 16) : Nat :=
  if enabled p s && decide (s i < 0) then
    if p == .soft then 1 else 0
  else 2

theorem safe (p s i) (ok : 0 ≤ s i) : retain p s i = 2 := by
  simp [retain,show ¬s i < 0 by omega]

theorem majorityTie (s : Score) (h : votes s = 8) (i : Fin 16) :
    retain .majority s i = 2 ∧ retain .window s i = 2 := by
  simp [retain,enabled,h]

theorem bounded (p s i) : retain p s i ≤ 2 := by
  unfold retain
  split <;> simp
  split <;> decide

-- Improvement of the signed linear surrogate, in units of half a
-- contribution. This makes no convexity claim about the future stream.
def improvement (s : Score) (i : Fin 16) (k : Nat) : Int :=
  ((k : Int)-2)*s i

theorem nonnegative (p s i) : 0 ≤ improvement s i (retain p s i) := by
  unfold retain
  split
  · rename_i h
    simp only [Bool.and_eq_true, decide_eq_true_eq] at h
    have neg := h.2
    split <;> simp [improvement] <;> omega
  · simp [improvement]

theorem localBest (s : Score) (i : Fin 16) (k : Nat) (hk : k ≤ 2) :
    improvement s i k ≤ improvement s i (retain .harm s i) := by
  have casesK : k = 0 ∨ k = 1 ∨ k = 2 := by omega
  by_cases h : s i < 0 <;> rcases casesK with rfl | rfl | rfl <;>
    simp [retain,enabled,h,improvement] <;> omega

def gain (s : Score) (policy : Fin 16 → Nat) : List (Fin 16) → Int
  | [] => 0
  | i::is => improvement s i (policy i) + gain s policy is

theorem bestMask (s : Score) (policy : Fin 16 → Nat)
    (ok : ∀ i, policy i ≤ 2) (indices : List (Fin 16)) :
    gain s policy indices ≤ gain s (retain .harm s) indices := by
  induction indices with
  | nil => exact Int.le_refl _
  | cons i is ih =>
    exact Int.add_le_add (localBest s i _ (ok i)) ih

structure Memory (W T : Type) where
  file : Nat
  ticks : Nat
  scores : Score
  weights : Fin 16 → W
  rest : T

variable {W T : Type} (scale : Nat → W → W)

def enter (p : Policy) (m : Memory W T) (file : Nat) : Memory W T :=
  if boundary p m.file file m.ticks then
    { file := file, ticks := 0, scores := fun _ => 0,
      weights := fun i => scale (retain p m.scores i) (m.weights i), rest := m.rest }
  else m

theorem preserve (p : Policy) (m : Memory W T) (file : Nat) :
    (enter scale p m file).rest = m.rest := by
  unfold enter
  split <;> rfl

theorem inside (p : Policy) (m : Memory W T) (h : m.ticks < 65536) :
    enter scale p m m.file = m := by
  simp [enter,boundary,show m.ticks ≠ 65536 by omega]

theorem kept (identity : ∀ x, scale 2 x = x) (p : Policy) (m : Memory W T)
    (file : Nat) (i : Fin 16) (h : 0 ≤ m.scores i) :
    (enter scale p m file).weights i = m.weights i := by
  unfold enter
  split <;> simp [safe p _ _ h,identity]

theorem freshEvidence (p : Policy) (m : Memory W T) (file : Nat)
    (h : boundary p m.file file m.ticks = true) :
    (enter scale p m file).scores = (fun _ => 0) ∧
    (enter scale p m file).ticks = 0 := by simp [enter,h]

-- The row is chosen from the past, before learning the observed bit.
def advance (p : Policy) (learn : Memory W T → Bool → Memory W T)
    (m : Memory W T) (event : Nat × Bool) :=
  let start := enter scale p m event.1
  { learn start event.2 with ticks := start.ticks+1, file := event.1 }

theorem synchronized (p : Policy) (a b : Memory W T) (same : a = b)
    (learnA learnB : Memory W T → Bool → Memory W T)
    (eq : ∀ x y, learnA x y = learnB x y) (events : List (Nat × Bool)) :
    events.foldl (advance scale p learnA) a =
    events.foldl (advance scale p learnB) b := by
  rw [same,show learnA = learnB from funext fun x => funext (eq x)]

def menu := [Policy.single_keep,.harm,.majority,.soft,.window]
def keys := menu.flatMap fun p =>
  [true,false].flatMap fun c => [0,87].map fun k => (p,c,k)

end Selective

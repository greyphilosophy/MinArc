import Inheritance

namespace WeightReuse

inductive Plan where
  | base | single_keep | restore | blend | wide_restore | wide_blend
  deriving DecidableEq, Repr

def plans := [Plan.base, .single_keep, .restore, .blend, .wide_restore, .wide_blend]
def keys := plans.flatMap fun p =>
  [true,false].flatMap fun c => [0,87].map fun k => (p,c,k)

-- Number of halves of the frozen weight. Scores represent the signed
-- first-order change from moving the live weight toward the snapshot.
def amount (blend : Bool) (s : Int) : Nat :=
  if 0 < s then (if blend then 1 else 2) else 0

theorem noEvidence (b : Bool) (s : Int) (h : s ≤ 0) : amount b s = 0 := by
  simp [amount, Int.not_lt.mpr h]

def gain (s : Int) (k : Nat) : Int := k * s

theorem localBest (s : Int) (k : Nat) (hk : k ≤ 2) :
    gain s k ≤ gain s (amount false s) := by
  have casesK : k = 0 ∨ k = 1 ∨ k = 2 := by omega
  by_cases h : 0 < s <;> rcases casesK with rfl | rfl | rfl <;>
    simp [amount, h, gain] <;> omega

variable {n : Nat}

def total (s : Fin n → Int) (k : Fin n → Nat) : List (Fin n) → Int
  | [] => 0
  | i::is => gain (s i) (k i) + total s k is

theorem optimalMask (s : Fin n → Int) (k : Fin n → Nat)
    (ok : ∀ i, k i ≤ 2) (indices : List (Fin n)) :
    total s k indices ≤ total s (fun i => amount false (s i)) indices := by
  induction indices with
  | nil => exact Int.le_refl _
  | cons i is ih => exact Int.add_le_add (localBest _ _ (ok i)) ih

structure State (n : Nat) where
  file : Nat
  left : Nat
  live : Fin n → Int
  frozen : Fin n → Int
  score : Fin n → Int

def enter (m : State n) (file : Nat) : State n :=
  if m.file = file then m else
    { m with file, left := 8192, frozen := m.live, score := fun _ => 0 }

theorem snapshot (m : State n) (file : Nat) (h : m.file ≠ file) :
    (enter m file).frozen = m.live ∧ (enter m file).left = 8192 ∧
    (enter m file).score = fun _ => 0 := by simp [enter,h]

-- The gradient is zero in inactive banks. The caller supplies the ordinary
-- post-update weights. Interpolation abstracts the actual binary32 operation.
def step (mix : Nat → Int → Int → Int) (b : Bool) (m : State n)
    (g updated : Fin n → Int) : State n :=
  if m.left = 0 then { m with live := updated } else
    let scores := fun i => m.score i + g i * (m.frozen i - m.live i)
    let next := if m.left = 1 then (fun i => mix (amount b (scores i)) (updated i) (m.frozen i)) else updated
    { m with left := m.left - 1, score := scores, live := next }

theorem frozenStable (mix b) (m : State n) (g updated) :
    (step mix b m g updated).frozen = m.frozen := by
  unfold step
  split <;> rfl

theorem oneShot (mix b) (m : State n) (g updated) :
    (step mix b m g updated).left = m.left - 1 ∧
    (m.left ≠ 1 → (step mix b m g updated).live = updated) := by
  by_cases h : m.left = 0
  · simp [step,h]
  · simp [step,h]
    intro hn
    simp [hn]

theorem inactive (mix b) (m : State n) (g updated) (i : Fin n) (h : g i = 0) :
    (step mix b m g updated).score i = m.score i := by
  unfold step
  split <;> simp [h]

-- Count decisions since the latest boundary, allowing arbitrary gradients
-- and ordinary updates. A short document cannot trigger a later replay.
def advance (mix b) (m : State n) (input : (Fin n → Int) × (Fin n → Int)) :=
  step mix b m input.1 input.2

theorem remaining (mix b) (m : State n)
    (xs : List ((Fin n → Int) × (Fin n → Int))) :
    (xs.foldl (advance mix b) m).left = m.left - xs.length := by
  induction xs generalizing m with
  | nil => simp
  | cons x xs ih =>
    rw [List.foldl_cons, ih, List.length_cons]
    unfold advance
    rw [(oneShot mix b m x.1 x.2).1]
    omega

theorem trigger (mix b) (m : State n) (file : Nat) (h : m.file ≠ file)
    (xs : List ((Fin n → Int) × (Fin n → Int))) :
    (xs.foldl (advance mix b) (enter m file)).left = 1 ↔ xs.length = 8191 := by
  rw [remaining, (snapshot m file h).2.1]
  omega

end WeightReuse

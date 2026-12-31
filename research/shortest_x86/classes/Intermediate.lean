import TransformClasses

namespace Intermediate
open TransformClasses

-- Every decision includes its file boundary information. The distinction
-- between coded and inferred bits disappears only after checking inference.
inductive Decision where
  | coded (file : Nat) (value : Bool)
  | inferred (file : Nat) (value : Bool)

def event : Decision → Nat × Bool
  | .coded f b | .inferred f b => (f,b)

structure Path where
  steps : List Decision
  side : List UInt8
  geo : List UInt8
  picture : List UInt8

def observe (p : Path) :=
  (p.steps.map event, p.side, p.geo, p.picture)

theorem observationEquivalence : Equivalence (same observe) :=
  equivalence observe

theorem omitChecked (pre post : List Decision) (f : Nat) (b inferred : Bool)
    (ok : inferred = b) :
    (pre ++ .coded f b :: post).map event =
    (pre ++ .inferred f inferred :: post).map event := by
  simp [ok, event]

-- Substitution is sound only under a common continuation.
theorem substitute (a b : Path) (h : same observe a b)
    (decode : (List (Nat × Bool) × List UInt8 × List UInt8 × List UInt8) → List UInt8) :
    decode (observe a) = decode (observe b) := congrArg decode h

-- Different continuations need their own reconstruction witnesses.
theorem terminal {α β : Type} (restore : α → Option β) (a b : α) (target : β)
    (ha : restore a = some target) (hb : restore b = some target) :
    same restore a b := ha.trans hb.symm

-- A complete minimum in each class preserves the global minimum.
-- The assumptions specify soundness and coverage of the reduction.
theorem reduce {α κ : Type} (key : α → κ) (price : α → Nat)
    (all kept : List α) (winner : α)
    (sound : ∀ x ∈ kept, x ∈ all)
    (cover : ∀ x ∈ all, ∃ y ∈ kept, key y = key x ∧ price y ≤ price x)
    (hw : winner ∈ kept) (minimal : ∀ x ∈ kept, price winner ≤ price x) :
    winner ∈ all ∧ ∀ x ∈ all, price winner ≤ price x := by
  refine ⟨sound winner hw, ?_⟩
  intro x hx
  obtain ⟨y,hy,_,hle⟩ := cover x hx
  exact Nat.le_trans (minimal y hy) hle

-- Costs charge loader, packed decoder, main, side, seismic and picture.
def plan : List (Nat × Nat × Nat) :=
  [(0,1102+12928+497026+4628+37781+18275,4),
   (0,1102+13127+496757+4628+37781+18275,4),
   (0,1102+13201+496533+4628+37781+18275,4),
   (1,1098+13154+496660+4573+37781+18271,0),
   (1,1098+13209+496418+4573+37781+18271,0),
   (1,1004+85+13209+496418+4573+37781+18271,0)]

def menu := plan.flatMap fun (k,n,z) =>
  (if z = 0 then [0] else [0,z]).flatMap fun t =>
    [0,1,1,2,1,2,2,3].map fun m => (k,n-t-m)

def kept : List (Nat × Nat) := [(0,571513),(1,571338)]

set_option maxRecDepth 5000 in
theorem ledger :
    menu.length = 72 ∧
    kept.all (fun r => menu.contains r) = true ∧
    menu.all (fun x => kept.any fun r =>
      x.1 == r.1 && decide (r.2 ≤ x.2)) = true ∧
    menu.contains (1,571338) = true ∧
    menu.all (fun x => decide (571338 ≤ x.2)) = true := by
  decide +kernel
end Intermediate

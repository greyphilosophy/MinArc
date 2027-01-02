import Std

namespace MinArc.Contribution

-- bank 0 uses slots 56..63 and bank 1 uses 64..71. Lane 64
-- is a sentinel, so an inactive private slot has no direct effect.
def physical (b j : Nat) := if j < 56 then j else j + 8*b

def omitted (b i : Nat) :=
  if i < 56 then i else if 56+8*b = i/8*8 then 56+i%8 else 64

theorem exactMask (b i j : Nat) (hb : b < 2) (hi : i < 72) (hj : j < 64) :
    omitted b i = j ↔ physical b j = i := by
  unfold omitted physical
  split <;> split <;> first | omega | (split <;> omega)

theorem remaining (b i : Nat) :
    let n := 64 - (if omitted b i < 64 then 1 else 0 : Nat)
    n = 63 ∨ n = 64 := by
  dsimp only
  split <;> decide

-- Loss can be any signed fixed-grid score. The observation can include
-- the completed prefix and its next bit. Counterfactual state is never
-- copied back to the full trajectory.
structure Model (S X : Type) where
  update : Bool → S → X → S
  loss : Bool → S → X → Int

variable {S X : Type} (m : Model S X)

def cost (voteDrop trainDrop : Bool) (s : S) : List X → Int
  | [] => 0
  | x::xs => m.loss voteDrop s x + cost voteDrop trainDrop (m.update trainDrop s x) xs

def direct (s : S) (xs : List X) := cost m true false s xs - cost m false false s xs

def feedback (s t : S) (xs : List X) := cost m true true t xs - cost m true false s xs

theorem splitLoss (s : S) (xs : List X) :
    cost m true true s xs - cost m false false s xs =
    direct m s xs + feedback m s s xs := by
  unfold direct feedback
  omega

theorem firstStep (s : S) (x : X) (xs : List X) :
    feedback m s s (x::xs) =
      feedback m (m.update false s x) (m.update true s x) xs := by
  simp [feedback,cost]; omega

theorem noFeedback (s : S) (xs : List X)
    (same : ∀ t x, m.update true t x = m.update false t x) :
    feedback m s s xs = 0 := by
  induction xs generalizing s with
  | nil => simp [feedback,cost]
  | cons a l ih =>
    rw [firstStep, same]
    exact ih _

theorem inactive (s : S) (x : X) (xs : List X)
    (off : m.loss true s x = m.loss false s x) :
    direct m s (x::xs) = direct m (m.update false s x) xs := by
  simp [direct,cost,off]; omega

-- Exact ELF delta in microbits, including arithmetic rounding and
-- termination separately from the observed fixed-grid loss delta.
theorem allCosts (full drop streamFull streamDrop frozen learned : Int) :
    8000000 * (drop-full) = frozen + (learned-frozen) +
      (8000000*(streamDrop-streamFull)-learned) +
      8000000*((drop-streamDrop)-(full-streamFull)) := by omega

-- Simulate two implementations under the invariant that all live
-- tensors, priors, coder registers and the phase clock agree. The
-- omitted slot is deliberately unconstrained.
theorem simulation {A B Y : Type} (R : A → B → Prop)
    (skip : A → X → A) (isolated : B → X → B)
    (voteA : A → X → Y) (voteB : B → X → Y)
    (same : ∀ a b x, R a b → voteA a x = voteB b x)
    (step : ∀ a b x, R a b → R (skip a x) (isolated b x))
    (a : A) (b : B) (h : R a b) (xs : List X) (x : X) :
    voteA (xs.foldl skip a) x = voteB (xs.foldl isolated b) x := by
  induction xs generalizing a b with
  | nil => exact same a b x h
  | cons z zs ih => exact ih _ _ (step a b z h)

theorem maskVote (i j : Nat) (p q : Nat) (live : j ≠ i → p = q) :
    (if j = i then 0 else p) = (if j = i then 0 else q) := by
  by_cases h : j = i
  · simp [h]
  · simp [h,live h]

def grid := (72 :: List.range 72).map fun i => [i,72,64,30]

theorem size : grid.length = 73 := by decide

end MinArc.Contribution

namespace MinArc.Contribution

-- Compare a stronger update to a weaker one from identical starting
-- state. Fit loss re-scores the past after the update. Future loss is
-- always scored before each new observation is used for learning.
structure UpdateEffect where
  fit : Int
  own : Int
  ensemble : Int

def overtrains (e : UpdateEffect) := e.fit < 0 ∧ 0 < e.own
def interferes (e : UpdateEffect) := e.own ≤ 0 ∧ 0 < e.ensemble

theorem differentMechanisms (e : UpdateEffect) :
    ¬ (overtrains e ∧ interferes e) := by
  unfold overtrains interferes
  omega

theorem removalInsufficient (loss : Int) (h : 0 < loss) :
    ∃ a b : UpdateEffect, a.ensemble = loss ∧ b.ensemble = loss ∧
      overtrains a ∧ interferes b := by
  exact ⟨⟨-1,1,loss⟩, ⟨-1,-1,loss⟩, rfl, rfl, ⟨by simp,by simp⟩, ⟨by simp,h⟩⟩

-- Rerating the past never earns bytes. Only future savings can pay
-- for an adaptive switch, including arithmetic and reader overhead.
theorem switchPays (base reduced extra : Int) :
    reduced + extra < base ↔ extra < base - reduced := by omega

end MinArc.Contribution

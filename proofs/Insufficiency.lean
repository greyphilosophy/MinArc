import proofs.TransformBytes
import proofs.Witness

/-! Scope is part of each claim. A finite comparison proves a strict
separation from its listed controls only. -/
namespace MinArc.Insufficiency
open TransformBytes Witness

def Beats (controls : List Nat) (candidate : Nat) : Prop :=
  controls ≠ [] ∧ ∀ c ∈ controls, candidate < c

def check (controls : List Nat) (candidate : Nat) : Bool :=
  !controls.isEmpty && controls.all (candidate < ·)

theorem sound (controls : List Nat) (candidate : Nat) :
    check controls candidate = true ↔ Beats controls candidate := by
  simp [check, Beats, List.all_eq_true]

-- A verified witness proves a language gap only if the controls cover
-- every valid old price from below, even for unvisited descriptions.
theorem separation {D E X : Type} {old : Language D X} {ext : Language E X}
    {x : X} {cs : List Nat} {k : Nat}
    (valid : Valid ext x k) (win : Beats cs k)
    (covers : ∀ j, Valid old x j → ∃ c ∈ cs, c ≤ j) :
    Valid ext x k ∧ ∀ j, Valid old x j → k < j := by
  refine ⟨valid, ?_⟩
  intro j v
  obtain ⟨c,m,h⟩ := covers j v
  exact Nat.lt_of_lt_of_le (win.2 c m) h

-- 1. A noncausal primitive cannot be synthesized even at arbitrary
-- depth by the fixed forward instruction set in TransformBytes.
theorem primitive (f : Bytes → Bytes) (x y : Bytes) (n : Nat)
    (same : x.take n = y.take n) (different : (f x).take n ≠ (f y).take n) :
    ¬ ∃ p : List Op, ∀ z, run p z = f z := by
  rintro ⟨p,h⟩
  apply different
  rw [← h, ← h, ← runTake, ← runTake, same]

-- 2. Charge a composition against the unchanged case AND both singles.
theorem composition (a b c ab : Nat) :
    Beats [a,b,c] ab ↔ ab < a ∧ ab < b ∧ ab < c := by
  simp [Beats, or_imp, forall_and]

-- 3. One binary split gives at most two leaves. A feasible deeper
-- construction below every shallow price refutes depth-one sufficiency.
inductive Tree where
  | leaf (price : Nat)
  | split (a b : Tree)

def depth : Tree → Nat
  | .leaf _ => 0
  | .split a b => max (depth a) (depth b) + 1

def cost : Tree → Nat
  | .leaf n => n
  | .split a b => cost a + cost b

theorem recursion (legal : Tree → Prop) (cs : List Nat) (t : Tree)
    (ok : legal t) (win : Beats cs (cost t))
    (cover : ∀ a, legal a → depth a ≤ 1 → cost a ∈ cs) :
    1 < depth t ∧ ∀ a, legal a → depth a ≤ 1 → cost t < cost a := by
  constructor
  · apply Nat.lt_of_not_ge
    intro h
    exact Nat.lt_irrefl _ (win.2 _ (cover t ok (by omega)))
  · exact fun a h d => win.2 _ (cover a h d)

-- 4. Shared state may change all payloads. No independence assumption.
theorem shared (setup joined resetSum frame count : Nat) :
    setup + joined + frame < resetSum + count * frame ↔
    setup < (resetSum + count * frame) - (joined + frame) := by omega

theorem sharedPayload (joined resetSum : Nat) (gain : joined < resetSum)
    (frame count : Nat) (many : 1 ≤ count) :
    joined + frame < resetSum + count * frame := by
  have h := Nat.mul_le_mul_right frame many
  rw [Nat.one_mul] at h
  omega

-- 5. Only a different wire spelling, with a common semantic object.
theorem description {α β γ : Type} (old : α → Option γ) (new : β → Option γ)
    (a : α) (b : β) (x : γ) (ha : old a = some x) (hb : new b = some x)
    (tag bits prior : Nat) (enough : tag + (bits+7)/8 < prior) :
    old a = new b ∧ ∀ common : Nat, common+tag+(bits+7)/8 < common+prior := by
  constructor
  · rw [ha,hb]
  · intro; omega

-- A replacement of the guidance alone keeps the suffix byte for byte.
theorem fixedSuffix (suffix other : Nat) (h : suffix = 622988) :
    511909 < suffix + other := by omega

theorem external {D X : Type} {L : Language D X} {x : X}
    (witness : Valid L x 511909) :
    ¬ Optimal L x 630769 ∧ ∀ o, Optimal L x o → 118860 ≤ 630769-o :=
  counterexample witness (by decide)

end MinArc.Insufficiency

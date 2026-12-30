import Std

namespace Reach
-- Every finite byte word is generated, even words which trap. 'run'
-- supplies the machine semantics and a finite fuel bound.
inductive Word : List UInt8 → Prop where
  | empty : Word []
  | emit {xs} (b : UInt8) : Word xs → Word (b :: xs)

theorem complete (xs : List UInt8) : Word xs := by
  induction xs with
  | nil => exact .empty
  | cons b _ ih => exact .emit b ih

def reachable (run : Nat → List UInt8 → Option (List UInt8))
    (fuel budget : Nat) (target : List UInt8) :=
  ∃ xs, Word xs ∧ xs.length ≤ budget ∧ run fuel xs = some target

-- A sound overapproximation can exclude a region without running it.
theorem exclude {X Y A : Type} (run : X → Y) (abstract : Y → A)
    (region : X → Prop) (possible : A → Prop) (goal : Y)
    (sound : ∀ x, region x → possible (abstract (run x)))
    (miss : ¬ possible (abstract goal)) :
    ¬ ∃ x, region x ∧ run x = goal := by
  rintro ⟨x,h,rfl⟩
  exact miss (sound x h)

-- Sharing a continuation is sufficient for dominance when costs add.
structure Rep (S : Type) where
  state : S
  bytes : Nat

theorem dominance {S : Type} (x y : Rep S) (same : x.state = y.state)
    (cheap : x.bytes ≤ y.bytes) (next : S → Nat) :
    x.bytes + next x.state ≤ y.bytes + next y.state := by
  rw [same]
  omega

abbrev Grammar := List (Nat × Nat)
inductive Price : Grammar → Nat → Prop where
  | stop : Price [] 0
  | left {g n a b} : Price g n → Price ((a,b)::g) (a+n)
  | right {g n a b} : Price g n → Price ((a,b)::g) (b+n)

def floorCost : Grammar → Nat
  | [] => 0
  | (a,b)::g => min a b + floorCost g

theorem bound {g n} (p : Price g n) : floorCost g ≤ n := by
  induction p with
  | stop => exact Nat.le_refl _
  | left _ ih => exact Nat.add_le_add (Nat.min_le_left _ _) ih
  | right _ ih => exact Nat.add_le_add (Nat.min_le_right _ _) ih

theorem attained (g : Grammar) : Price g (floorCost g) := by
  induction g with
  | nil => exact .stop
  | cons pair g ih =>
    rcases pair with ⟨a,b⟩
    simp only [floorCost]
    by_cases h : a ≤ b
    · rw [Nat.min_eq_left h]
      exact .left ih
    · rw [Nat.min_eq_right (by omega : b ≤ a)]
      exact .right ih

-- A validated witness plus lower bounds for all regions certifies a
-- minimum. The represented branch may be a relaxation of real layouts.
def Layout (fixed : Nat) (g : Grammar) (n : Nat) :=
  ∃ k, Price g k ∧ fixed + k ≤ n

theorem lower {fixed g n} (h : Layout fixed g n) :
    fixed + floorCost g ≤ n := by
  obtain ⟨k,p,hk⟩ := h
  exact Nat.le_trans (Nat.add_le_add_left (bound p) _) hk

-- Persistent frontiers must not silently forget an open region.
def Covers {X : Type} (regions : List (X → Prop)) (x : X) :=
  ∃ r ∈ regions, r x

theorem refine {X : Type} (p a b : X → Prop) (rs : List (X → Prop))
    (partition : ∀ x, p x ↔ a x ∨ b x) (x : X) :
    Covers (p::rs) x ↔ Covers (a::b::rs) x := by
  simp [Covers, partition, or_assoc]

theorem certify {valid : Nat → Prop} {menu : Nat → Prop} {n : Nat}
    (witness : valid n) (cover : ∀ k, valid k → menu k)
    (closed : ∀ k, menu k → n ≤ k) :
    valid n ∧ ¬ ∃ k, valid k ∧ k < n := by
  refine ⟨witness, ?_⟩
  rintro ⟨k,hk,h⟩
  exact Nat.not_lt_of_ge (closed k (cover k hk)) h

end Reach

import Std

namespace MinArc.SharedTiers

-- H,W,C are 0,1,2. The canonical labels use first occurrence order.
abbrev Tier := Fin 3
abbrev Policy := Fin 5

def bank (p : Policy) (t : Tier) : Nat :=
  match p.val with
  | 0 => t.val
  | 1 => if t.val = 2 then 1 else 0
  | 2 => if t.val = 1 then 1 else 0
  | 3 => if t.val = 0 then 0 else 1
  | _ => 0

-- Every possible assignment of tiers to banks induces one of these
-- equivalence relations, regardless of bank names.
theorem exhaustive (f : Tier → Nat) :
    ∃ p : Policy, ∀ i j : Tier, bank p i = bank p j ↔ f i = f j := by
  have cases3 : ∀ i : Tier, i = 0 ∨ i = 1 ∨ i = 2 := by decide
  by_cases a : f 0 = f 1
  · by_cases b : f 0 = f 2
    · refine ⟨4, ?_⟩
      intro i j
      rcases cases3 i with rfl|rfl|rfl <;> rcases cases3 j with rfl|rfl|rfl <;>
        simp [bank] <;> omega
    · refine ⟨1, ?_⟩
      intro i j
      rcases cases3 i with rfl|rfl|rfl <;> rcases cases3 j with rfl|rfl|rfl <;>
        simp [bank] <;> omega
  · by_cases b : f 0 = f 2
    · refine ⟨2, ?_⟩
      intro i j
      rcases cases3 i with rfl|rfl|rfl <;> rcases cases3 j with rfl|rfl|rfl <;>
        simp [bank] <;> omega
    · by_cases c : f 1 = f 2
      · refine ⟨3, ?_⟩
        intro i j
        rcases cases3 i with rfl|rfl|rfl <;> rcases cases3 j with rfl|rfl|rfl <;>
          simp [bank] <;> omega
      · refine ⟨0, ?_⟩
        intro i j
        rcases cases3 i with rfl|rfl|rfl <;> rcases cases3 j with rfl|rfl|rfl <;>
          simp [bank] <;> omega

def update {A : Type} (p : Policy) (s : Nat → A) (t : Tier) (new : A) :=
  fun k => if k = bank p t then new else s k

theorem visible {A : Type} (p : Policy) (s : Nat → A) (t u : Tier) (new : A) :
    update p s t new (bank p u) =
      if bank p u = bank p t then new else s (bank p u) := rfl

theorem independent {A : Type} (s : Nat → A) (t u : Tier) (new : A) (h : u ≠ t) :
    update 0 s t new (bank 0 u) = s (bank 0 u) := by
  apply if_neg
  exact fun e => h (Fin.ext e)

structure State (A B : Type) where
  weights : Nat → A
  recall : Nat → B
  previous : Tier → Nat

variable {A B : Type}
def step (p q : Policy) (train : A → B → Nat → Nat → A × B)
    (s : State A B) (e : Tier × Nat) : State A B :=
  let t := e.1
  let z := train (s.weights (bank p t)) (s.recall (bank q t)) (s.previous t) e.2
  ⟨update p s.weights t z.1, update q s.recall t z.2,
    fun u => if u = t then e.2 else s.previous u⟩

-- Replay requires the same causal order, even for separate coder streams.
theorem replay (p q : Policy) (train : A → B → Nat → Nat → A × B)
    (s : State A B) (xs ys : List (Tier × Nat)) :
    (xs ++ ys).foldl (step p q train) s =
      ys.foldl (step p q train) (xs.foldl (step p q train) s) :=
  List.foldl_append

-- The receipt is an empirical input. Any common reader charge cancels.
def offsets (id : Nat) : Nat × Nat × Nat :=
  match id with
  | 0 => (169571, 115153, 85608)
  | 1 => (169614, 115203, 85608)
  | 2 => (169588, 115153, 85615)
  | 3 => (169571, 115165, 85590)
  | 4 => (169628, 115208, 85598)
  | 5 => (169588, 115468, 85608)
  | 6 => (169632, 115513, 85608)
  | 7 => (169604, 115468, 85615)
  | 8 => (169588, 115496, 85590)
  | 9 => (169645, 115532, 85598)
  | 10 => (169562, 115153, 85880)
  | 11 => (169606, 115203, 85880)
  | 12 => (169578, 115153, 85887)
  | 13 => (169562, 115165, 85863)
  | 14 => (169619, 115208, 85871)
  | 15 => (169571, 115124, 85850)
  | 16 => (169614, 115178, 85850)
  | 17 => (169588, 115124, 85856)
  | 18 => (169571, 115127, 85833)
  | 19 => (169628, 115174, 85839)
  | 20 => (169619, 115406, 86095)
  | 21 => (169663, 115454, 86095)
  | 22 => (169633, 115406, 86100)
  | 23 => (169619, 115428, 86078)
  | 24 => (169675, 115467, 86083)
  | _ => (0,0,0)

def packet (w m : Policy) : Nat :=
  let (a,b,c) := offsets (5*w.val+m.val)
  20 + (356941 + (356941-211127) + 7)/8 + a+b+c

theorem unique : ∀ w m : Policy, packet w m ≥ 433191 ∧
    (packet w m = 433191 ↔ w = 0 ∧ m = 3) := by decide

theorem complete (reader : Nat) (w m : Policy) :
    reader + packet 0 3 ≤ reader + packet w m :=
  Nat.add_le_add_left (unique w m).1 _

theorem receipt : packet 0 0 = 433197 ∧ packet 4 4 = 434090 ∧
    1803496 + packet 0 3 = 2236687 := by decide
end MinArc.SharedTiers

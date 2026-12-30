import proofs.Bank
namespace MinArc.Switch
abbrev Idx := Fin 4
abbrev Row := Idx → Nat
abbrev State := Option Idx

def tag : State → Idx → Nat
  | none, _ => 2
  | some x, y => if x = y then 1 else 3

-- Entries count renormalizations only. Each interval adds two closing bits.
def edge (prev : State) (r : Row) (i : Idx) := tag prev i + r i + 2

inductive Path : List Row → State → Nat → Prop where
  | done (p) : Path [] p 0
  | step {rs p n} (r : Row) (i : Idx) :
      Path rs (some i) n → Path (r :: rs) p (edge p r i + n)

def least (f : Row) := Bank.cheapest (f 0) [f 1, f 2, f 3]

theorem low (f : Row) : (∃ i, least f = f i) ∧ ∀ i, least f ≤ f i := by
  obtain ⟨mem, lb⟩ := Bank.minimum (f 0) [f 1, f 2, f 3]
  constructor
  · simp only [List.mem_cons, List.not_mem_nil, or_false] at mem
    rcases mem with h|h|h|h
    · exact ⟨0,h⟩
    · exact ⟨1,h⟩
    · exact ⟨2,h⟩
    · exact ⟨3,h⟩
  · intro i
    apply lb
    have h := (show ∀ x : Fin 4, x = 0 ∨ x = 1 ∨ x = 2 ∨ x = 3 by decide) i
    rcases h with h|h|h|h <;> simp [h]

def best : List Row → State → Nat
  | [], _ => 0
  | r :: rs, p => least fun i => edge p r i + best rs (some i)

theorem optimal (rs : List Row) (p : State) :
    Path rs p (best rs p) ∧ ∀ n, Path rs p n → best rs p ≤ n := by
  induction rs generalizing p with
  | nil =>
    refine ⟨Path.done _, ?_⟩
    intro n _
    exact Nat.zero_le _
  | cons r rs ih =>
    obtain ⟨⟨i, hi⟩, lb⟩ := low (fun j => edge p r j + best rs (some j))
    rw [best]
    constructor
    · rw [hi]
      exact Path.step r i (ih (some i)).1
    · intro n h
      cases h with
      | step _ j tail => exact Nat.le_trans (lb j) (Nat.add_le_add_left ((ih _).2 _ tail) _)

-- All regions share a single 32-bit lookahead guard and final byte padding.
def packet (header bits : Nat) := header + (bits + 32 + 7) / 8

theorem packetOptimal (h : Nat) (rs : List Row) (n : Nat) (path : Path rs none n) :
    packet h (best rs none) ≤ packet h n := by
  have bound := (optimal rs none).2 n path
  unfold packet
  omega

def two (i : Idx) : List Bool := [decide (2 ≤ i.val), i.val % 2 == 1]

def selector : State → Idx → List Bool
  | none, i => two i
  | some p, i => if p = i then [false] else true :: two i

def readTwo : List Bool → Option (Idx × List Bool)
  | a :: b :: rest => some ((if a then if b then 3 else 2 else if b then 1 else 0), rest)
  | _ => none

def readSelector : State → List Bool → Option (Idx × List Bool)
  | none, xs => readTwo xs
  | some p, false :: xs => some (p, xs)
  | some _, true :: xs => readTwo xs
  | some _, [] => none

theorem selectorSize (p : State) (i : Idx) : (selector p i).length = tag p i := by
  cases p with
  | none => rfl
  | some p => by_cases h : p = i <;> simp [selector, tag, h, two]

theorem selectorInverse (p : State) (i : Idx) (rest : List Bool) :
    readSelector p (selector p i ++ rest) = some (i,rest) := by
  have decoded : readTwo (two i ++ rest) = some (i,rest) := by
    have h := (show ∀ x : Fin 4, x = 0 ∨ x = 1 ∨ x = 2 ∨ x = 3 by decide) i
    rcases h with h|h|h|h <;> rw [h] <;> rfl
  cases p with
  | none => exact decoded
  | some p =>
    by_cases h : p = i
    · subst p; simp [selector,readSelector]
    · simp [selector,h,readSelector,decoded]

def menu (old h : Nat) (grids : List (List Row)) :=
  Bank.cheapest old (grids.map fun rs => packet h (best rs none))

theorem menuOptimal (old h : Nat) (grids : List (List Row)) :
    menu old h grids ≤ old ∧
    ∀ rs ∈ grids, ∀ n, Path rs none n → menu old h grids ≤ packet h n := by
  have lb := (Bank.minimum old (grids.map fun rs => packet h (best rs none))).2
  refine ⟨lb old (by simp), ?_⟩
  intro rs mem n hp
  exact Nat.le_trans (lb _ (List.mem_cons_of_mem _ (List.mem_map_of_mem mem)))
    (packetOptimal h rs n hp)

end MinArc.Switch

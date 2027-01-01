import proofs.Regret

/-!
Constructive improvement over replayable descriptions. The generic search
can change the generator itself when its policy is part of the description.
The Boolean instance below uses shared, previously decoded context pairs.
-/
namespace MinArc.Improve
open Witness

variable {D X : Type} {L : Language D X} {x : X}
abbrev Candidate (A : Language D X) (y : X) := {d // A.read d = some y}

def price (d : Candidate L x) := L.cost d.val

theorem validPrice (d : Candidate L x) : Valid L x (price d) :=
  ⟨d.val, d.property, rfl⟩

-- Search the whole generated list. Earlier candidates retain ties.
def choose (d : Candidate L x) : List (Candidate L x) → Candidate L x
  | [] => d
  | a :: rest => choose (if price a < price d then a else d) rest

theorem cheapest (d : Candidate L x) (xs : List (Candidate L x)) :
    price (choose d xs) ≤ price d ∧
    ∀ a ∈ xs, price (choose d xs) ≤ price a := by
  induction xs generalizing d with
  | nil => simp [choose]
  | cons a xs ih =>
    rw [choose]
    generalize ht : (if price a < price d then a else d) = t
    obtain ⟨bound, rest⟩ := ih t
    have both : price t ≤ price d ∧ price t ≤ price a := by
      rw [← ht]; split <;> omega
    refine ⟨by omega, ?_⟩
    intro b hb
    rcases List.mem_cons.mp hb with h | h
    · subst b; omega
    · exact rest b h

-- A generated witness refutes optimality and yields an actual replacement.
theorem constructive (d a : Candidate L x) (xs : List (Candidate L x))
    (seen : a ∈ xs) (gain : price a < price d) :
    Valid L x (price (choose d xs)) ∧ price (choose d xs) < price d ∧
    ¬ Optimal L x (price d) := by
  have lt := Nat.lt_of_le_of_lt ((cheapest d xs).2 a seen) gain
  exact ⟨validPrice _, lt, (counterexample (validPrice _) lt).1⟩

-- Recompute the neighborhood after each accepted change. Strict decline
-- in total charged price is the termination measure, with no fuel cutoff.
variable (next : Candidate L x → List (Candidate L x))

def improve (d : Candidate L x) : Candidate L x :=
  let a := choose d (next d)
  if _h : price a < price d then improve a else d
termination_by price d

theorem localMinimum (d : Candidate L x) :
    price (improve next d) ≤ price d ∧
    ∀ a ∈ next (improve next d), price (improve next d) ≤ price a := by
  induction d using improve.induct next with
  | case1 d a h ih =>
    rw [improve, dif_pos h]
    exact ⟨Nat.le_trans ih.1 (Nat.le_of_lt h), ih.2⟩
  | case2 d a h =>
    rw [improve, dif_neg h]
    exact ⟨Nat.le_refl _, fun b hb =>
      Nat.le_trans (Nat.le_of_not_gt h) ((cheapest d (next d)).2 b hb)⟩

namespace Pair
abbrev Context := Bool × Bool
abbrev Row := Context × Bool

-- Find a pair of observations indistinguishable to an old feature.
def conflict (f : Context → Bool) (a b : Row) : Bool :=
  f a.1 == f b.1 && a.2 != b.2

def diagnose (f : Context → Bool) (rows : List Row) :=
  (rows.flatMap fun a => rows.map fun b => (a,b)).find? fun pair =>
    conflict f pair.1 pair.2

theorem insufficient (f : Context → Bool) (rows : List Row) (a b : Row)
    (found : diagnose f rows = some (a,b)) (g : Bool → Bool) :
    g (f a.1) ≠ a.2 ∨ g (f b.1) ≠ b.2 := by
  unfold diagnose at found
  have h := List.find?_some found
  simp [conflict] at h
  rw [h.1]
  by_cases eq : g (f b.1) = a.2
  · exact Or.inr (by rw [eq]; exact h.2)
  · exact Or.inl eq

inductive Expr where
  | left | right | xor (a b : Expr)
  deriving DecidableEq

def eval : Expr → Context → Bool
  | .left, c => c.1
  | .right, c => c.2
  | .xor a b, c => eval a c ^^ eval b c

def grammar : Nat → List Expr
  | 0 => [.left, .right]
  | n+1 =>
    let prev := grammar n
    prev ++ prev.flatMap fun a => prev.map fun b => Expr.xor a b

def depth : Expr → Nat
  | .left | .right => 0
  | .xor a b => max (depth a) (depth b) + 1

theorem complete (e : Expr) (n : Nat) (h : depth e ≤ n) : e ∈ grammar n := by
  induction n generalizing e with
  | zero => cases e <;> simp [grammar, depth] at *
  | succ n ih =>
    rw [grammar]
    cases e with
    | left => exact List.mem_append_left _ (ih .left (Nat.zero_le _))
    | right => exact List.mem_append_left _ (ih .right (Nat.zero_le _))
    | xor a b =>
      simp [depth] at h
      exact List.mem_append_right _ (List.mem_flatMap.mpr
        ⟨a, ih a (by omega), List.mem_map.mpr ⟨b, ih b (by omega), rfl⟩⟩)

-- Each context pair and each prefix-tree node costs one byte. In this toy format a correct
-- prediction uses one byte and an error uses three. The reader is shared.
def nodes : Expr → Nat
  | .left | .right => 1
  | .xor a b => 1 + nodes a + nodes b

def flip (e : Expr) (row : Row) : Row :=
  (row.1, eval e row.1 ^^ row.2)

def codec : Language (Expr × List Row) (List Row) where
  read d := some (d.2.map (flip d.1))
  cost d := d.2.length + nodes d.1 + (d.2.map fun r => if r.2 then 3 else 1).sum

def pack (rows : List Row) (e : Expr) : Candidate codec rows :=
  ⟨(e, rows.map (flip e)), by
    change some ((rows.map (flip e)).map (flip e)) = some rows
    have inv : flip e ∘ flip e = id := by
      funext ⟨c, y⟩
      simp [Function.comp, flip]
    rw [List.map_map, inv, List.map_id]⟩

def search (rows : List Row) (n : Nat) :=
  (grammar n).map (pack rows)

theorem synthesized (rows : List Row) (n : Nat) (base e : Expr)
    (h : depth e ≤ n) (win : price (pack rows e) < price (pack rows base)) :
    Valid codec rows (price (choose (pack rows base) (search rows n))) ∧
    price (choose (pack rows base) (search rows n)) < price (pack rows base) ∧
    ¬ Optimal codec rows (price (pack rows base)) :=
  constructive _ (pack rows e) _ (List.mem_map.mpr ⟨e, complete e n h, rfl⟩) win

def sample : List Row :=
  [((false,false),false), ((false,true),true),
   ((true,false),true), ((true,true),false)]

example : diagnose Prod.fst sample = some ( ((false,false),false), ((false,true),true) ) :=
  by decide

example : price (pack sample .left) = 13 ∧
    price (choose (pack sample .left) (search sample 1)) = 11 := by decide

example : price (choose (pack (sample.take 2) .left) (search (sample.take 2) 1)) = 5 :=
  by decide

-- A conflict triggers synthesis. Absence of a conflict does not certify
-- global optimality. The neighborhood changes with the current feature.
def neighbors {rows : List Row} (d : Candidate codec rows) :=
  if (diagnose (eval d.val.1) rows).isSome then search rows 1 else []

example : price (improve neighbors (pack sample .left)) = 11 := by
  rw [improve, dif_pos (by decide)]
  rw [improve, dif_neg (by decide)]
  decide

-- One error saved exactly pays for the two extra nodes. Keep the old tree.
example : (choose (pack (sample.take 2) .left)
    [pack (sample.take 2) (.xor .left .right)]).val.1 = .left := by decide

end Pair
end MinArc.Improve

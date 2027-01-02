import proofs.Improve

/-! The split router selects the upper or routed neural forecast in each
history cell. Q24 prices are additive only because both experts learn on
every step, independently of the mask. Final decisions use ELF bytes. -/
namespace MinArc.NeuralImprove
open Witness Improve

abbrev Cell := Nat × Nat
def charge (c : Cell) (route : Bool) := if route then c.2 else c.1
def pick (c : Cell) : Bool := decide (c.2 < c.1)

def bill : List Cell → List Bool → Nat
  | [], _ => 0
  | c :: cs, bs => charge c (bs.headD false) + bill cs (bs.drop 1)

theorem synthesis (cs : List Cell) (bs : List Bool) :
    bill cs (cs.map pick) ≤ bill cs bs := by
  induction cs generalizing bs with
  | nil => simp [bill]
  | cons c cs ih =>
    have h : ∀ b, charge c (pick c) ≤ charge c b := by
      intro b
      cases b <;> simp [charge, pick] <;> split <;> omega
    simp only [List.map_cons, bill, List.headD_cons, List.drop_succ_cons, List.drop_zero]
    exact Nat.add_le_add (h _) (ih _)

-- A conflict is exactly a strict loss for BOTH possible unsplit policies.
def conflict (a b : Cell) : Prop :=
  (a.1 < a.2 ∧ b.2 < b.1) ∨ (a.2 < a.1 ∧ b.1 < b.2)

theorem diagnosis (a b : Cell) : conflict a b ↔
    ∀ v, charge a (pick a) + charge b (pick b) < charge a v + charge b v := by
  simp only [Bool.forall_bool, conflict, charge, pick, decide_eq_true_eq]
  split <;> split <;> simp <;> omega

-- Previous forecasts are available before decoding the current outcome.
def vote (id : Fin 16) (previous : Option Cell) : Bool :=
  match previous with
  | none => false
  | some (a,b) => decide (id.val ≠ 0 ∧ 2^(id.val-1) ≤ max (a-b) (b-a))

theorem disabled (previous : Option Cell) : vote 0 previous = false := by
  cases previous <;> simp [vote]

-- A strict ELF witness offered by a newly synthesized policy remains an
-- improvement even after recursive neighborhood changes.
variable {D X : Type} {L : Language D X} {x : X}

theorem refinePolicy (next : Candidate L x → List (Candidate L x))
    (old new : Candidate L x) (member : new ∈ next old)
    (smaller : price new < price old) :
    Valid L x (price (improve next old)) ∧ price (improve next old) < price old ∧
    ∀ a ∈ next (improve next old), price (improve next old) ≤ price a := by
  have gain := (constructive old new _ member smaller).2.1
  refine ⟨validPrice _, ?_, (localMinimum next old).2⟩
  rw [improve, dif_pos gain]
  exact Nat.lt_of_le_of_lt (localMinimum next _).1 gain

end MinArc.NeuralImprove

namespace MinArc.NeuralImprove

-- Match the optimizer's ordered probe schedule. Strict comparison keeps
-- the first equal-cost policy, including the incumbent.
def neighbors (i : Nat) : List Nat :=
  if i = 0 then [1,5,9,13] else
    ([i-1,i+1] ++ (if 2 ≤ i then [i-2] else []) ++ [i+2]).filter (· ≤ 15)

def step (cost : Nat → Nat) (i : Nat) :=
  (neighbors i).foldl (fun a b => if cost b < cost a then b else a) i

theorem bestProbe (cost : Nat → Nat) (i : Nat) :
    cost (step cost i) ≤ cost i ∧
    ∀ j ∈ neighbors i, cost (step cost i) ≤ cost j := by
  unfold step
  generalize neighbors i = xs
  induction xs generalizing i with
  | nil => simp
  | cons a xs ih =>
    rw [List.foldl_cons]
    generalize he : (if cost a < cost i then a else i) = t
    have h : cost t ≤ cost i ∧ cost t ≤ cost a := by
      rw [← he]; split <;> omega
    obtain ⟨bound, rest⟩ := ih t
    refine ⟨by omega, ?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with eq | mem
    · subst j; omega
    · exact rest j mem

theorem stopped (cost : Nat → Nat) (i : Nat) (done : step cost i = i) :
    ∀ j ∈ neighbors i, cost i ≤ cost j := by
  have h := (bestProbe cost i).2
  rwa [done] at h

end MinArc.NeuralImprove

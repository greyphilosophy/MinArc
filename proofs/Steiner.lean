import proofs.Reconstruction

namespace MinArc.Steiner
open MinArc.Reconstruction
variable {n : Nat}

-- A chosen auxiliary node is materialized first. Its incident links
-- become root actions. The seed is paid exactly once per such branch.
structure Branch (n : Nat) where
  fee : Nat
  menu : List (Action n)
  plan : List (Action n)

def Branch.price (b : Branch n) := b.fee + cost b.plan

theorem steinerMinimum (branches : List (Branch n)) (winner : Branch n)
    (member : winner ∈ branches)
    (solved : ∀ b ∈ branches, Optimal b.menu b.plan)
    (least : ∀ b ∈ branches, winner.price ≤ b.price) :
    Path winner.menu empty winner.plan full ∧
    ∀ b ∈ branches, ∀ p, Path b.menu empty p full →
      winner.price ≤ b.fee + cost p := by
  refine ⟨(solved winner member).1, ?_⟩
  intro b hb p hp
  exact Nat.le_trans (least b hb) (Nat.add_le_add_left ((solved b hb).2 p hp) _)

-- Nested records: two independent subtrees, or one seed subtree
-- followed by a correction subtree. The split descriptor is three bytes.
inductive Tree where
  | leaf (bytes : Nat)
  | fork (left right : Tree)

def bytes : Tree → Nat
  | .leaf k => k
  | .fork x y => 3 + bytes x + bytes y

inductive Refines : Tree → Tree → Prop where
  | leaf {a b} : a ≤ b → Refines (.leaf a) (.leaf b)
  | fork {a b c d} : Refines a c → Refines b d → Refines (.fork a b) (.fork c d)

theorem recursivePrice {a b} (h : Refines a b) : bytes a ≤ bytes b := by
  induction h with
  | leaf h => exact h
  | fork _ _ l r => simp only [bytes]; omega

theorem nestedInverse {w : Nat} (a b : BitVec w) :
    ((a ^^^ b) ^^^ a) = b ∧ ((a ^^^ b) ^^^ b) = a := by
  constructor
  · rw [BitVec.xor_comm a b]
    simp [BitVec.xor_assoc]
  · simp [BitVec.xor_assoc]

-- All child references reuse the same predictor. Edge charges include
-- references. At least one edge is required to amortize a positive fee.
theorem shared (seed : Nat) (edges : List Nat) (used : 1 ≤ edges.length) :
    seed + edges.sum ≤ edges.length * seed + edges.sum := by
  have h := Nat.mul_le_mul_right seed used
  rw [Nat.one_mul] at h
  omega

-- Charge each destination's possible dual shortfall once. For the
-- extended menu, add the remaining discounts to the cut potential.
def reserve (discount : Fin n → Nat) (vs : List (Fin n)) (s : Mask n) :=
  (vs.map fun i => if s i then 0 else discount i).sum

theorem spend (discount : Fin n → Nat) (vs : List (Fin n)) (s : Mask n)
    (a : Action n) (ok : legal s a = true) :
    reserve discount vs (advance s a) +
      (if a.target ∈ vs then discount a.target else 0) ≤ reserve discount vs s := by
  have fresh := (Bool.and_eq_true _ _ |>.mp ok).1
  have no : s a.target = false := by simpa using fresh
  induction vs with
  | nil => simp [reserve]
  | cons i vs ih =>
    simp only [reserve, List.map_cons, List.sum_cons, List.mem_cons] at ih ⊢
    by_cases eq : i = a.target
    · subst i
      simp [advance, put, no] at ih ⊢
      split at ih <;> omega
    · simp [advance, put, eq, Ne.symm eq] at ih ⊢
      omega

theorem reducedCost (menu : List (Action n)) (cuts : List (Cut n))
    (vs : List (Fin n)) (discount : Fin n → Nat)
    (cover : ∀ a ∈ menu, a.target ∈ vs)
    (priced : ∀ a ∈ menu, load cuts a ≤ a.bytes + discount a.target) :
    Bellman menu (fun s => potential cuts s + reserve discount vs s) := by
  intro s a ha ok
  have debit := spend discount vs s a ok
  rw [if_pos (cover a ha)] at debit
  have step : potential cuts (advance s a) ≤ potential cuts s + load cuts a := by
    clear priced
    induction cuts with
    | nil => simp [potential, load]
    | cons c cs ih =>
      have h := hitStep c ok
      simp only [potential, load, List.map_cons, List.sum_cons] at ih ⊢
      omega
  have h := priced a ha
  change potential cuts (advance s a) + reserve discount vs (advance s a) ≤ potential cuts s + reserve discount vs s + a.bytes
  omega

theorem prune {menu plan} (cuts : List (Cut n)) (vs : List (Fin n))
    (discount : Fin n → Nat) (fee incumbent : Nat)
    (cert : Bellman menu (fun s => potential cuts s + reserve discount vs s))
    (test : incumbent + potential cuts empty + reserve discount vs empty ≤
      fee + potential cuts full)
    (alt : Path menu empty plan full) : incumbent ≤ fee + cost plan := by
  have h := lowerBound cert alt
  change potential cuts full + reserve discount vs full ≤ potential cuts empty + reserve discount vs empty + cost plan at h
  omega

-- Search forward from the available block and backward from the target.
theorem meet {α : Type} (f g : α → α) (src dst : α)
    (inv : ∀ x, g (g x) = x) : f src = g dst ↔ g (f src) = dst := by
  constructor
  · intro h; rw [h,inv]
  · intro h; rw [← h,inv]

theorem retain (old graph : Nat) : min old graph ≤ old := Nat.min_le_left _ _
end MinArc.Steiner

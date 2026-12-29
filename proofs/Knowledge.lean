import proofs.Length

namespace MinArc.Knowledge
open MinArc.V1

-- All four entries use the same unit and exclude common decoder infrastructure.
structure Bill where
  stored : Nat
  generator : Nat
  residual : Nat
  framing : Nat
  deriving Repr, DecidableEq

def Bill.total (b : Bill) := b.stored + b.generator + b.residual + b.framing

-- Exact break-even law, without truncated natural subtraction.
theorem exchange (old new : Bill) :
    new.total < old.total ↔
    (new.generator : Int) - old.generator + (new.framing - (old.framing : Int)) <
      (old.stored : Int) - new.stored + (old.residual - (new.residual : Int)) := by
  unfold Bill.total
  omega

theorem dominated (a b : Bill) (s : a.stored ≤ b.stored)
    (g : a.generator ≤ b.generator) (r : a.residual ≤ b.residual)
    (f : a.framing ≤ b.framing) : a.total ≤ b.total := by
  unfold Bill.total
  omega

-- At fixed sites, with common costs cancelled. Only the unique portion of
-- the dependency closure is charged again.
theorem sharing_flip (gross unique shared : Nat) :
    (gross < unique + shared ∧ unique < gross) ↔
      (unique < gross ∧ gross - unique < shared) := by omega

theorem reuse (setup perUse baseline count : Nat) (h : perUse ≤ baseline) :
    setup + count * perUse < count * baseline ↔ setup < count * (baseline - perUse) := by
  rw [Nat.mul_sub]
  have := Nat.mul_le_mul_left count h
  omega

-- Recipe is an accounting view over V1. A stored seed uses the literal
-- terminator. An omitted seed uses the empty program. A residual prefix
-- uses one prepend instruction and one data byte per symbol.
structure Recipe where
  seed : Option Bytes
  code : List Frame
  corrections : Bytes

def seedWire : Option Bytes → Bytes
  | none => []
  | some data => literal data

def Recipe.base (r : Recipe) := context r.code (seedWire r.seed)
def Recipe.wire (r : Recipe) := load r.corrections r.base
abbrev Recipe.Valid (r : Recipe) (x : Bytes) := decode r.wire = some x

def Recipe.bill (r : Recipe) : Bill :=
  ⟨(r.seed.getD []).length, (context r.code []).length, r.corrections.length,
    r.corrections.length + (if r.seed.isSome then 1 else 0)⟩

private theorem context_size (fs : List Frame) (seed : Bytes) :
    (context fs seed).length = (context fs []).length + seed.length := by
  induction fs with
  | nil => simp [context]
  | cons f fs ih =>
    change (wrap f (context fs seed)).length = (wrap f (context fs [])).length + _
    cases f <;> simp only [wrap, List.length_cons, ih] <;> omega

private theorem load_size (xs p : Bytes) :
    (load xs p).length = xs.length + xs.length + p.length := by
  induction xs with
  | nil => simp [load]
  | cons b xs ih => simp only [load, List.length_cons, ih]; omega

theorem exact_cost (r : Recipe) : r.wire.length = r.bill.total := by
  unfold Recipe.wire Recipe.base Recipe.bill Bill.total
  rw [load_size, context_size]
  cases r.seed <;> simp [seedWire, literal] <;> omega

-- Generated output is recomputed. Only the code and seed are transmitted.
theorem reconstruct (r : Recipe) (y : Bytes) (base : decode r.base = some y) :
    r.Valid (r.corrections ++ y) := by
  unfold decode at base
  split at base
  · next x h =>
    cases base
    unfold Recipe.Valid Recipe.wire decode
    rw [load_exec _ _ _ _ h]
  · contradiction

-- Factor any successful V1 bytecode into instruction frames and an optional seed.
-- This also handles literal data that looks like another opcode.
theorem factor (p : Bytes) (ok : exec p ≠ none) :
    ∃ fs seed, context fs (seedWire seed) = p := by
  match p with
  | [] => exact ⟨[], none, rfl⟩
  | op :: tail =>
    by_cases h0 : op = 0
    · subst op; exact ⟨[], some tail, rfl⟩
    by_cases h1 : op = 1
    · subst op
      cases tail with
      | nil => exact False.elim (ok rfl)
      | cons b rest =>
        have valid : exec rest ≠ none := by
          intro bad; apply ok; rw [byte_exec, bad]; rfl
        obtain ⟨fs, seed, eq⟩ := factor rest valid
        exact ⟨.byte b :: fs, seed, congrArg (fun t => 1 :: b :: t) eq⟩
    by_cases h2 : op = 2
    · subst op
      cases tail with
      | nil => exact False.elim (ok rfl)
      | cons n more =>
        cases more with
        | nil => exact False.elim (ok rfl)
        | cons b rest =>
          have valid : exec rest ≠ none := by
            intro bad; apply ok; rw [run_exec, bad]; rfl
          obtain ⟨fs, seed, eq⟩ := factor rest valid
          exact ⟨.run n b :: fs, seed, congrArg (fun t => 2 :: n :: b :: t) eq⟩
    have valid : exec tail ≠ none := by
      intro bad; apply ok; rw [exec_op op tail h0 h1 h2, bad]; rfl
    obtain ⟨fs, seed, eq⟩ := factor tail valid
    exact ⟨.apply op h0 h1 h2 :: fs, seed, congrArg (op :: ·) eq⟩
termination_by p.length
decreasing_by all_goals subst_vars <;> simp <;> omega

theorem joint_minimum (x : Bytes) :
    (∃ r : Recipe, r.Valid x ∧ r.bill.total = minLength x) ∧
    ∀ r : Recipe, r.Valid x → minLength x ≤ r.bill.total := by
  obtain ⟨⟨p, h, hp⟩, bound⟩ := exact_length x
  constructor
  · have valid : exec p ≠ none := by
      intro bad; unfold decode at h; rw [bad] at h; contradiction
    obtain ⟨fs, seed, eq⟩ := factor p valid
    let r : Recipe := ⟨seed, fs, []⟩
    have wire : r.wire = p := eq
    refine ⟨r, ?_, ?_⟩
    · unfold Recipe.Valid; rw [wire]; exact h
    · rw [← exact_cost, wire, hp]
  · intro r ok
    rw [← exact_cost]
    exact bound r.wire ok

-- Move residual prepend instructions into the generator. This changes
-- accounting labels but leaves every transmitted byte unchanged.
def Recipe.absorb (r : Recipe) : Recipe :=
  ⟨r.seed, r.corrections.map Frame.byte ++ r.code, []⟩

private theorem prepend_as_code (xs : Bytes) (fs : List Frame) (p : Bytes) :
    context (xs.map Frame.byte ++ fs) p = load xs (context fs p) := by
  induction xs with
  | nil => rfl
  | cons x xs ih => exact congrArg (fun t => 1 :: x :: t) ih

theorem absorb_spec (r : Recipe) : r.absorb.wire = r.wire ∧
    r.absorb.bill.residual = 0 ∧ r.absorb.bill.total = r.bill.total := by
  have same : r.absorb.wire = r.wire :=
    prepend_as_code r.corrections r.code (seedWire r.seed)
  refine ⟨same, rfl, ?_⟩
  rw [← exact_cost, ← exact_cost, same]

-- A lower bound on residual alone is vacuous in this labeling.
theorem zero_residual_optimum (x : Bytes) :
    ∃ r : Recipe, r.Valid x ∧ r.bill.residual = 0 ∧ r.bill.total = minLength x := by
  obtain ⟨r, ok, cost⟩ := (joint_minimum x).1
  obtain ⟨wire, noResidual, same⟩ := absorb_spec r
  refine ⟨r.absorb, ?_, noResidual, same.trans cost⟩
  unfold Recipe.Valid
  rw [wire]
  exact ok

#print axioms absorb_spec
#print axioms joint_minimum
#print axioms reconstruct
#print axioms exchange
end MinArc.Knowledge

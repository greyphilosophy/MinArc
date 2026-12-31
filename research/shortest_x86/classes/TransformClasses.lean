import Std

namespace TransformClasses

-- An observation includes framing. Equality concerns one input, not all inputs.
structure Framed where
  main : Nat
  side : Nat
  tail : List UInt8

variable {α β : Type}

abbrev same (observe : α → β) (a b : α) := observe a = observe b

theorem equivalence (observe : α → β) : Equivalence (same observe) :=
  ⟨fun _ => rfl, fun h => Eq.symm h, fun a b => Eq.trans a b⟩

def cheaper (cost : α → Nat) (a b : α) :=
  if cost a ≤ cost b then a else b

def pick (cost : α → Nat) (a : α) : List α → α
  | [] => a
  | b::bs => pick cost (cheaper cost a b) bs

theorem chosen (cost : α → Nat) (xs : List α) (a : α) :
    pick cost a xs ∈ a::xs ∧
    ∀ x ∈ a::xs, cost (pick cost a xs) ≤ cost x := by
  induction xs generalizing a with
  | nil => simp [pick]
  | cons b bs ih =>
    obtain ⟨hm,hl⟩ := ih (cheaper cost a b)
    rw [pick]
    constructor
    · rcases List.mem_cons.mp hm with e | e
      · rw [e]
        unfold cheaper
        split <;> simp
      · exact List.mem_cons_of_mem _ (List.mem_cons_of_mem _ e)
    · intro x hx
      have h := hl _ (List.mem_cons_self ..)
      rcases List.mem_cons.mp hx with rfl | hx
      · apply Nat.le_trans h
        unfold cheaper
        split <;> omega
      rcases List.mem_cons.mp hx with rfl | hx
      · apply Nat.le_trans h
        unfold cheaper
        split <;> omega
      exact hl _ (List.mem_cons_of_mem _ hx)

def representative [DecidableEq β] (observe : α → β) (cost : α → Nat)
    (a : α) (xs : List α) :=
  pick cost a (xs.filter fun b => decide (observe b = observe a))

theorem perClass [DecidableEq β] (obs : α → β) (cost : α → Nat)
    (a : α) (xs : List α) :
    let r := representative obs cost a xs
    r ∈ a::xs ∧ same obs r a ∧ cost r ≤ cost a ∧
      ∀ x ∈ xs, same obs x a → cost r ≤ cost x := by
  let ys := xs.filter fun x => decide (obs x = obs a)
  obtain ⟨hm,hl⟩ := chosen cost ys a
  change pick cost a ys ∈ a::xs ∧ same obs (pick cost a ys) a ∧ _
  have h : pick cost a ys ∈ a::xs ∧ same obs (pick cost a ys) a := by
    rcases List.mem_cons.mp hm with e | e
    · rw [e]; exact ⟨List.mem_cons_self ..,rfl⟩
    · obtain ⟨hx,he⟩ := List.mem_filter.mp e
      exact ⟨List.mem_cons_of_mem _ hx,of_decide_eq_true he⟩
  exact ⟨h.1,h.2,hl a (List.mem_cons_self ..),fun x hx he =>
    hl x (List.mem_cons_of_mem _ (List.mem_filter.mpr ⟨hx,decide_eq_true he⟩))⟩

-- Preservation of unsigned below (JB) on a single 64 KiB address page.
theorem lowWord (x y : Nat) (h : x / 65536 = y / 65536) :
    x % 65536 < y % 65536 ↔ x < y := by omega

theorem bounded (start stop x y : Nat) (h : start / 65536 = stop / 65536)
    (a : start ≤ x) (b : x ≤ stop) (c : start ≤ y) (d : y ≤ stop) :
    x % 65536 < y % 65536 ↔ x < y := by
  apply lowWord
  omega

theorem overshoot (i limit step : Nat) (h : i < limit) (hs : step ≤ 5) :
    i + step ≤ limit + 4 := by omega
end TransformClasses

namespace TransformClasses
-- One triple per pinned input, with its observed class, file size and
-- number of trailing zero bytes eligible for implicit representation.
def bases : List (Nat × Nat × Nat) :=
  [(0,571740,4),(1,571752,4),(2,571751,4),(3,571801,4),
   (4,571796,4),(5,571777,4),(1,571756,4),(7,571774,4),
   (8,571716,4),(9,571719,4),(10,571741,4),(11,571742,4),
   (12,571734,4),(8,571707,4),(14,571735,4),(15,571537,0)]

def costs := bases.flatMap fun (k,n,z) =>
  (if z = 0 then [0] else [0,z]).flatMap fun t =>
    [0,1,1,2,1,2,2,3].map fun m => (k,n-t-m)

def expected : List (Nat × Nat) :=
  [(0,571733),(1,571745),(2,571744),(3,571794),(4,571789),
   (5,571770),(7,571767),(8,571700),(9,571712),(10,571734),
   (11,571735),(12,571727),(14,571728),(15,571534)]

set_option maxRecDepth 10000 in
set_option maxHeartbeats 8000000 in
theorem certificate :
    costs.length = 248 ∧ expected.length = 14 ∧
    expected.all (fun r => costs.contains r) = true ∧
    costs.all (fun x => expected.any fun r =>
      x.1 == r.1 && decide (r.2 ≤ x.2)) = true ∧
    expected.contains (15,571534) = true ∧
    expected.all (fun r => decide (571534 ≤ r.2)) = true := by
  decide +kernel
end TransformClasses

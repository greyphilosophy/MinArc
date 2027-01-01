namespace Association.Frontier

-- Membership is earned by a complete two-layout receipt. Unknown is
-- different from a known loss, even when every singleton is unprofitable.
def outstanding (domain measured : List Nat) :=
  domain.filter fun m => !(measured.contains m)

theorem exact (domain measured : List Nat) (m : Nat) :
    m ∈ outstanding domain measured ↔ m ∈ domain ∧ m ∉ measured := by
  simp [outstanding]

theorem closed (domain measured : List Nat) (cost : Nat → Nat)
    (empty : outstanding domain measured = []) (best : Nat)
    (lower : ∀ m ∈ measured, cost best ≤ cost m) :
    ∀ m ∈ domain, cost best ≤ cost m := by
  intro m hm
  apply lower
  apply Classical.byContradiction
  intro missing
  have member := (exact domain measured m).mpr ⟨hm, missing⟩
  simp [empty] at member

def interaction (base a b both : Int) := a+b-base-both

theorem profitable (base a b both : Int) :
    both < base ↔ (a-base)+(b-base) < interaction base a b both := by
  unfold interaction
  omega

-- Complete ELF prices from sharing/JOINT.md.
example : 571239 < 571243 ∧ 571239 < 571253 ∧
    571236 < 571239 ∧ interaction 571239 571243 571253 571236 = 21 := by decide

def initial : List Nat := [0,1,2,4,8,16,31]
theorem originalGap : (outstanding (List.range 32) initial).length = 25 ∧
    6 ∈ outstanding (List.range 32) initial := by decide

end Association.Frontier

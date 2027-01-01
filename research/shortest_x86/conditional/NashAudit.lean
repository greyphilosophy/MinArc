import proofs.Mixer
import Conditional
import Measured

namespace NashAudit
-- Profiles are valid configurations. A coalition controls the listed coordinates.
abbrev Profile (n : Nat) := Fin n → Nat
variable {n : Nat} (C : Profile n → Nat) (x : Profile n)
def stable (k : Nat) := ∀ (s : List (Fin n)), s.length ≤ k →
  ∀ y, (∀ i, i ∉ s → y i = x i) → C x ≤ C y
def radius (k : Nat) := ∀ y, (∃ s : List (Fin n), s.length ≤ k ∧
  ∀ i, y i ≠ x i → i ∈ s) → C x ≤ C y
theorem coalition (k : Nat) : stable C x k ↔ radius C x k := by
  constructor
  · rintro h y ⟨s,l,d⟩
    exact h s l y fun i hi => Classical.byContradiction fun ne => hi (d i ne)
  · intro h s l y e
    exact h y ⟨s,l,fun i ne => Classical.byContradiction fun a => ne (e i a)⟩

def nash := ∀ i : Fin n, ∀ v : Nat, C x ≤ C (fun j => if j = i then v else x j)
theorem single : nash C x ↔ stable C x 1 := by
  constructor
  · intro h s l y e
    cases s with
    | nil =>
      have eq : y = x := funext fun i => e i (by simp)
      exact eq.symm ▸ Nat.le_refl (C x)
    | cons i t =>
      have ht : t = [] := by simpa using l
      subst t
      have eq : y = fun j => if j = i then y i else x j := by
        funext j
        by_cases a : j = i
        · simp [a]
        · simp [a,e j (by simp [a])]
      exact eq.symm ▸ h i (y i)
  · intro h i v
    apply h [i] (by simp)
    intro j hj
    simp at hj
    simp [hj]

def trap (d : Nat) (y : Profile 2) :=
  if y 0 = 0 ∧ y 1 = 0 then d+1 else
  if y 0 ≠ 0 ∧ y 1 ≠ 0 then 1 else d+2
theorem gap (d : Nat) : nash (trap d) (fun _ => 0) ∧
    trap d (fun _ => 0) = trap d (fun _ => 1) + d ∧
    ∀ y, trap d (fun _ => 1) ≤ trap d y := by
  refine ⟨?_, by simp [trap,Nat.add_comm], ?_⟩
  · intro i v
    have hi : i = 0 ∨ i = 1 := by omega
    rcases hi with rfl | rfl <;> simp [trap] <;> split <;> omega
  · intro y
    simp [trap]
    split
    · omega
    · split <;> omega

-- Worst ideal one-bit log loss decreases as the smaller frequency increases.
open MinArc.V1 MinArc.Adaptive
def floorFreq (w : UInt8) := min (freq w false) (freq w true)
theorem minimax (w : UInt8) :
    floorFreq w ≤ floorFreq (weight 32768) ∧
    (floorFreq w = 128 ↔ w.toNat = 127 ∨ w.toNat = 128) := by
  have h : floorFreq (weight 32768) = 128 := by decide
  rw [h]
  simp [floorFreq,freq]
  omega

-- A policy can sacrifice worst-case guarantee for a better realized outcome.
theorem tradeoff : floorFreq 192 < floorFreq (weight 32768) ∧
    freq (weight 32768) false < freq 192 false := by decide

open Conditional
def groupFloor (r : Nat) :=
  if r < 13237 then 496410 else if r < 13496 then 496400 else 496274
theorem evidence : (∀ p ∈ offers, 13208 ≤ p.1 ∧ groupFloor p.1 ≤ p.2) ∧
    (13208,496410) ∈ offers ∧ (13543,496274) ∈ offers := by decide

theorem cut (r s : Nat) (hr : 13208 ≤ r) (hs : groupFloor r ≤ s) :
    571332 ≤ cost (r,s) := by
  unfold groupFloor at hs
  simp only [cost]
  split at hs
  · omega
  · split at hs <;> omega

theorem improvement :
    (∀ a b : Nat, (∀ p ∈ offers, a ≤ p.1 ∧ b ≤ p.2) →
      cost (a,b) + 136 ≤ 571332) ∧
    (∀ p ∈ offers, 571332 ≤ cost p) ∧ (∃ p ∈ offers, cost p = 571332) := by
  refine ⟨?_,?_,measured.1⟩
  · intro a b h
    have ha := (h _ evidence.2.1).1
    have hb := (h _ evidence.2.2).2
    simp only [cost] at *
    omega
  · rintro ⟨r,s⟩ hp
    exact cut r s (evidence.1 _ hp).1 (evidence.1 _ hp).2

-- Two balanced ANS tables averaged before coding would need a finer grid.
theorem finerGrid : (∀ z : Nat, min z (514-z) ≤ 257) ∧
    (∀ w : UInt8, 2 * floorFreq w < 257) ∧
    (∀ b : Bool, freq 127 b + freq 128 b = 257) := by
  refine ⟨fun z => by omega, ?_, by decide⟩
  intro w
  have h := (minimax w).1
  have e : floorFreq (weight 32768) = 128 := by decide
  omega

theorem independent : (∀ p ∈ offers, 13208 ≤ p.1 ∧ 496274 ≤ p.2) ∧
    cost (13208,496274) = 571196 := by decide

end NashAudit

namespace NashAudit
-- With no structure on total price, any unexamined profile can hide a win.
theorem unseen {A : Type} [DecidableEq A] (seen : A → Prop) (u : A)
    (miss : ¬ seen u) (price : A → Nat) (inc : Nat) (pos : 0 < inc) :
    ∃ alt : A → Nat, (∀ a, seen a → alt a = price a) ∧ alt u < inc := by
  refine ⟨fun a => if a = u then 0 else price a, ?_, by simp [pos]⟩
  intro a ha
  have h : a ≠ u := fun e => miss (e ▸ ha)
  simp [h]
open Conditional
theorem baseline (p : Nat × Nat) (hp : p ∈ offers) : 571196 ≤ cost p := by
  obtain ⟨a,b⟩ := independent.1 p hp
  have h := familyFloor 61714 p.1 p.2 13208 496274 a b
  unfold cost
  omega
end NashAudit

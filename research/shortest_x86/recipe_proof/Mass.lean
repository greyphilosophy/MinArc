import Bounds
namespace Recursive

-- Prefix tags: seed 00, expand 01, compose 10, flip 11bbb (111 unused).
-- Child mass is in units of 1/d. The next denominator is 32*d*d.
def stepUnits (s d : Nat) := 8*d*d + 8*s*d + 8*s*s + 7*s*d

theorem capacity (s d : Nat) (h : s ≤ d) : stepUnits s d + d*d ≤ 32*d*d := by
  have a := Nat.mul_le_mul_right d h
  have b := Nat.mul_le_mul h h
  unfold stepUnits
  simp only [Nat.mul_assoc]
  omega

-- Only the canonical compact representative can be necessary, even for
-- syntax deeper than the finite prior used for scheduling.
theorem representative (prices : Key → Nat) (p : Recipe) :
    normalize (canonical (normalize p)) = normalize p ∧
    charge prices (canonical (normalize p)) ≤ charge prices p :=
  ⟨reachable _, dominates prices p⟩

-- In units of one incumbent's mass, a one-byte improvement weighs 256.
-- Saturate at 256 and round sub-unit contributions upward.
def bucket (n cost : Nat) := if cost < n then 256 else 1

theorem byteThreshold (n cost : Nat) (h : cost < n) :
    256 * 256^cost ≤ 256^n := by
  rw [Nat.mul_comm, ← Nat.pow_succ]
  exact Nat.pow_le_pow_right (by decide) h

theorem safeBucket (n lower cost : Nat) (h : lower ≤ cost) :
    bucket n cost ≤ bucket n lower := by
  unfold bucket
  split <;> split <;> omega

def budget (n : Nat) (f : Key → Nat) (t : Region) :=
  (t.keys.map (fun k => bucket n (f k))).sum

theorem contribution (n : Nat) (f : Key → Nat) (t : Region) (k : Key)
    (h : k ∈ t.keys) : bucket n (f k) ≤ budget n f t := by
  unfold budget
  generalize t.keys = xs at *
  induction xs with
  | nil => simp at h
  | cons a xs ih =>
    simp only [List.mem_cons] at h
    simp only [List.map_cons, List.sum_cons]
    rcases h with eq | tail
    · subst a; omega
    · have := ih tail
      omega

theorem massMinimum (prices f : Key → Nat) (w : Key) (n : Nat)
    (sound : ∀ k, f k ≤ prices k) (hit : prices w = n)
    (small : budget n f root < 256) :
    ∀ p, charge prices (canonical w) ≤ charge prices p := by
  intro p
  have bound : n ≤ f (normalize p) := by
    apply Nat.le_of_not_gt
    intro bad
    have h := contribution n f root _ (covers (normalize p))
    rw [bucket, if_pos bad] at h
    omega
  have h := sound (normalize p)
  unfold charge
  rw [reachable, hit, show expanded (canonical w) = false from plain 7 w]
  simp only [Bool.false_eq_true, ↓reduceIte]
  omega

theorem outstanding (prices f : Key → Nat) (n : Nat)
    (sound : ∀ k, f k ≤ prices k) (p : Recipe)
    (win : charge prices p < fixed + n) :
    normalize p ∈ refineAt f n root := by
  apply necessary f n _ root (covers _)
  have h := sound (normalize p)
  unfold charge at win
  omega

end Recursive

namespace Recursive
-- On denominator 256^cost the incumbent-relative mass is 256^n.
-- Saturating each term at 256 preserves the one-byte decision.
theorem cappedUpper (n lower cost : Nat) (h : lower ≤ cost) :
    min (256^n) (256 * 256^cost) ≤ bucket n lower * 256^cost := by
  unfold bucket
  split
  · exact Nat.min_le_right _ _
  · rw [Nat.one_mul]
    exact Nat.le_trans (Nat.min_le_left _ _) (Nat.pow_le_pow_right (by decide) (by omega))

theorem familyClosed (prices : Key → Nat) (n : Nat) (k : Key)
    (floor : n ≤ prices k) (p : Recipe) (same : normalize p = k) :
    fixed + n ≤ charge prices p := by
  unfold charge
  rw [same]
  omega

-- A missing family must not be discharged by a small syntax prior.
example : ¬ budget 14415 (fun k => if k.val = 40 then 0 else 14415) root < 256 := by
  have h := contribution 14415 (fun k => if k.val = 40 then 0 else 14415)
    root 40 (covers 40)
  have e : bucket 14415 (if (40 : Key).val = 40 then 0 else 14415) = 256 := by decide
  rw [e] at h
  omega
end Recursive

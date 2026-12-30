import Std

namespace Conditioned

-- Rational bounds for the diagonal adjustment with probability p/q.
-- The gradient multiplier is c*q^2 / (c*q^2 + norm*p*(q-p)).
theorem curvature (p q : Nat) (hp : p ≤ q) :
    4*p*(q-p) ≤ q*q := by
  obtain ⟨r, rfl⟩ := Nat.exists_eq_add_of_le hp
  rw [Nat.add_sub_cancel_left, Nat.mul_assoc, Nat.add_mul, Nat.mul_add,
      Nat.mul_add, Nat.mul_comm r p]
  rcases Nat.le_total p r with h|h
  · have a := Nat.mul_le_mul_right p h
    have b := Nat.mul_le_mul_right r h
    have m := Nat.mul_le_mul_right (r-p) h
    rw [Nat.mul_sub,Nat.mul_sub,Nat.mul_comm r p] at m
    rw [Nat.mul_comm r p] at a
    omega
  · have a := Nat.mul_le_mul_right p h
    have b := Nat.mul_le_mul_right r h
    have m := Nat.mul_le_mul_right (p-r) h
    rw [Nat.mul_sub,Nat.mul_sub,Nat.mul_comm r p] at m
    rw [Nat.mul_comm r p] at a
    omega

theorem damp (c p q norm : Nat) (hc : 0 < c) (hq : 0 < q) :
    0 < c*q*q ∧ c*q*q ≤ c*q*q + norm*p*(q-p) := by
  exact ⟨Nat.mul_pos (Nat.mul_pos hc hq) hq, Nat.le_add_right ..⟩

theorem family : 1+(3+4+4)*3=34 := by decide

-- Only the trainer caches probabilities. The state generating PPM levels
-- depends solely on labels. The residual learner also sees the level.
variable {P S : Type} (prob : P → Nat) (next : P → Bool → P)
  (update : S → Nat → Bool → S)

def record (p : P) : List Bool → List (Nat × Bool)
  | [] => []
  | y::ys => (prob p,y) :: record (next p y) ys

def online (p : P) (s : S) : List Bool → S
  | [] => s
  | y::ys => online (next p y) (update s (prob p) y) ys

theorem cache (p : P) (s : S) (ys : List Bool) :
    (record prob next p ys).foldl (fun a v => update a v.1 v.2) s =
    online prob next update p s ys := by
  induction ys generalizing p s with
  | nil => rfl
  | cons y ys ih =>
    simp only [record,List.foldl_cons,online]
    exact ih _ _
end Conditioned

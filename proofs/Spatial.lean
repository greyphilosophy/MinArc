import Init
namespace Spatial

-- Binary mismatch and lag agreement partition the sampled pairs.
def mismatch (p : Bool × Bool) : Nat := if p.1 = p.2 then 0 else 1
theorem correlation (xs : List (Bool × Bool)) :
    (xs.map mismatch).sum + (xs.map (fun p => 1 - mismatch p)).sum = xs.length := by
  induction xs with
  | nil => rfl
  | cons p xs ih =>
    simp only [List.map_cons, List.sum_cons, List.length_cons]
    have h : mismatch p ≤ 1 := by unfold mismatch; split <;> decide
    omega

theorem factor (n w : Nat) (divides : n % w = 0) :
    8*w*(n/w) = 8*n := by
  rw [Nat.mul_assoc, Nat.mul_div_cancel' (Nat.dvd_of_mod_eq_zero divides)]

-- A score is the externally evaluated conditional bit estimate plus row cost.
def score (w entropy : Nat) := 8*w + entropy
theorem prefer (w v e f : Nat) :
    score w e < score v f ↔ e + 8*w < f + 8*v := by
  unfold score
  omega

-- Extra width must pay for itself in estimated conditional coding savings.
theorem wider (w extra e f : Nat) :
    score (w + extra) e < score w f ↔ 8*extra + e < f := by
  unfold score
  omega

-- The furthest right tap lies 12 pixels beyond the prior row anchor.
theorem causal (i stride row shift : Nat) (s : 16 ≤ stride)
    (r : 1 ≤ row) (h : shift ≤ 12) : i + shift < i + row*stride := by
  have t := Nat.mul_le_mul_right stride r
  omega

theorem reflection (x width : Nat) (h : x < width) :
    width - 1 - (width - 1 - x) = x := by omega

def price (body : Nat) := 48 + 40 + 17 + body
def keep (incumbent trial : Nat) := if trial < incumbent then trial else incumbent
theorem nonincrease (old body : Nat) : keep old (price body) ≤ old := by
  unfold keep
  split <;> omega

theorem minimum (old : Nat) (xs : List Nat) :
    let best := xs.foldl keep old
    (best = old ∨ best ∈ xs) ∧ best ≤ old ∧ ∀ x ∈ xs, best ≤ x := by
  induction xs generalizing old with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨a,b,c⟩ := ih (keep old x)
    simp only [List.foldl_cons, List.mem_cons]
    unfold keep at a b c ⊢
    split at a <;> rename_i h
    · simp only [if_pos h] at b c ⊢
      exact ⟨Or.inr a, by omega, fun y hy => hy.elim (fun e => e.symm ▸ b) (c y)⟩
    · simp only [if_neg h] at b c ⊢
      exact ⟨a.imp_right Or.inr, b, fun y hy => hy.elim (fun e => by omega) (c y)⟩

-- Stream lengths from evidence/spatial.json in selector order.
theorem measured :
    ([19634,19363,19597,19579,19513,19363].map price).foldl keep (88+1+513216) = 19468 := by
  decide

end Spatial

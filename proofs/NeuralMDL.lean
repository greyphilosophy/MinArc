import Std
namespace NeuralMDL

-- Every choice is the cost of a quantized distribution, including its
-- serialized row. Use the same scale for bytes and bits when lifting rational costs.
structure Choice where
  model : Nat
  loss : Nat

def cost (c : Choice) := 8*c.model+c.loss
def pick (a b : Choice) := if cost b < cost a then b else a
theorem lesser (a b : Choice) :
    cost (pick a b) ≤ cost a ∧ cost (pick a b) ≤ cost b := by
  unfold pick
  split <;> omega

def best (s a b c : Choice) := pick (pick (pick s a) b) c
theorem rowMinimum (s a b c x : Choice) (hx : x ∈ [s,a,b,c]) :
    cost (best s a b c) ≤ cost x := by
  have h := lesser s a
  have k := lesser (pick s a) b
  have t := lesser (pick (pick s a) b) c
  unfold best
  simp at hx
  rcases hx with rfl|rfl|rfl|rfl <;> omega

-- With a fixed mask, independently cheaper rows minimize additive cost.
theorem combine (xs : List (Choice × Choice))
    (h : ∀ p ∈ xs, cost p.1 ≤ cost p.2) :
    (xs.map fun p => cost p.1).sum ≤ (xs.map fun p => cost p.2).sum := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    exact Nat.add_le_add (h x (by simp)) (ih (fun p hp => h p (by simp [hp])))

-- Half-open integer intervals, zero-based offset within the current range.
def edge (w k t : Nat) := w*k/t
def slot (w x t : Nat) := ((x+1)*t-1)/w

theorem below (w k t x : Nat) (hw : 0 < w) (ht : 0 < t) :
    x < edge w k t ↔ slot w x t < k := by
  unfold edge slot
  rw [Nat.div_lt_iff_lt_mul hw, Nat.mul_comm k w]
  have hp : 0 < (x+1)*t := Nat.mul_pos (Nat.succ_pos x) ht
  change x+1 ≤ w*k/t ↔ _
  rw [Nat.le_div_iff_mul_le ht]
  omega

theorem inverse (w l u t x : Nat) (hw : 0 < w) (ht : 0 < t) :
    (edge w l t ≤ x ∧ x < edge w u t) ↔ (l ≤ slot w x t ∧ slot w x t < u) := by
  have a := below w l t x hw ht
  have b := below w u t x hw ht
  omega

theorem nonempty (w l u t : Nat) (ht : 0 < t) (hw : t ≤ w) (h : l < u) :
    edge w l t < edge w u t := by
  unfold edge
  have x := Nat.div_mul_le_self (w*l) t
  have y := Nat.mul_le_mul_left w h
  rw [Nat.mul_succ] at y
  apply (Nat.le_div_iff_mul_le ht).mpr
  rw [Nat.succ_mul]
  omega

theorem normalized (lo hi : Nat) (a : 2^31 < hi) (b : lo < 2^31)
    (c : lo < 2^30 ∨ 3*2^30 < hi) :
    256*65535 < hi-lo := by omega

def price (model payload : Nat) := 48 + 40 + 9 + model + payload
theorem threshold (m n old : Nat) : price m n < old ↔ m+n+98 ≤ old := by
  unfold price
  omega
end NeuralMDL

namespace NeuralMDL

-- The chosen symbol receives at most one extra interval unit.
theorem rounding (w l u t : Nat) (p : 0 < t) :
    (edge w u t - edge w l t)*t ≤ w*(u-l)+t := by
  have a := Nat.div_mul_le_self (w*u) t
  have b := Nat.mod_add_div (w*l) t
  have c := Nat.mod_lt (w*l) p
  unfold edge
  rw [Nat.mul_sub,Nat.sub_mul]
  rw [Nat.mul_comm t] at b
  omega

-- Conditional counting argument. B lower-bounds log2 of a product
-- of row multinomials. The expanded row masses cost at most two
-- additional bits in aggregate. The scaled final interval bound
-- below and the measured B are premises, not verified trace extraction.
theorem countingFloor (B shifts stream final : Nat)
    (range : 2^30 ≤ final)
    (product : final * 2^B ≤ 2^32 * 2^2 * 2^shifts)
    (finish : shifts + 32 ≤ 8*stream) : B + 28 ≤ 8*stream := by
  have h := Nat.le_trans (Nat.mul_le_mul_right (2^B) range) product
  rw [← Nat.pow_add,← Nat.pow_add,← Nat.pow_add] at h
  have a := (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp h
  omega

theorem calgaryFloor (stream : Nat) (h : 11548244+28 ≤ 8*stream) :
    1443534 ≤ stream ∧ 621806 < stream := by omega

def grid : List (Nat × Nat) :=
  [(30770,1488226),(31990,1478462),(32159,1477575),(32471,1477447)]
def costs := grid.map fun x => price x.1 x.2
theorem measured : costs = [1519093,1510549,1509831,1510015] ∧
    1509831 ∈ costs ∧ costs.all (fun x => decide (1509831 ≤ x)) = true ∧
    621806 < 1509831 := by decide
end NeuralMDL

namespace NeuralMDL
-- Adding 1/2^30 to each of 256 masses inflates the row total by
-- 1+1/4194304. The following exact inequality avoids real logarithms.
theorem expansion (a n : Nat) (h : n ≤ a) :
    (a+1)^n * (a-n) ≤ a^n * a := by
  induction n with
  | zero => simp
  | succ n ih =>
    have step : (a+1)*(a-(n+1)) ≤ a*(a-n) := by
      have e : a-n = a-(n+1)+1 := by omega
      rw [e,Nat.mul_succ,Nat.succ_mul]
      omega
    rw [Nat.pow_succ, Nat.mul_assoc]
    calc
      _ ≤ (a+1)^n * (a*(a-n)) := Nat.mul_le_mul_left _ step
      _ = (a+1)^n * (a-n) * a := by ac_rfl
      _ ≤ (a^n*a)*a := Nat.mul_le_mul_right _ (ih (by omega))
      _ = _ := by rw [Nat.pow_succ]

theorem twoBits (a n : Nat) (pos : 0 < a) (h : 4*n ≤ 3*a) :
    (a+1)^n ≤ a^n * 4 := by
  apply Nat.le_of_mul_le_mul_right _ (show 0 < a-n by omega)
  rw [Nat.mul_assoc (a^n)]
  exact Nat.le_trans (expansion a n (by omega)) (Nat.mul_le_mul_left _ (by omega))

theorem calgaryExpansion (events : Nat) (h : events = 3141622) :
    (4194304+1)^events ≤ 4194304^events * 4 := twoBits _ _ (by decide) (by omega)
end NeuralMDL

namespace NeuralMDL
-- An active row pays both the compressed table and its uint16 length.
-- Shared table and mask are charged once, independent of these switches.
theorem rowGate (sharedLoss neuralLoss storedBytes : Nat) :
    cost ⟨storedBytes + 2, neuralLoss⟩ < cost ⟨0,sharedLoss⟩ ↔
      neuralLoss + 8*storedBytes + 16 < sharedLoss := by
  unfold cost
  simp only
  omega

theorem cutRecovery (lo hi cutLow cutHigh value : Nat)
    (span : 0 < hi-lo) (t : Nat) (pos : 0 < t)
    (a : lo + edge (hi-lo) cutLow t ≤ value)
    (b : value < lo + edge (hi-lo) cutHigh t) :
    cutLow ≤ slot (hi-lo) (value-lo) t ∧ slot (hi-lo) (value-lo) t < cutHigh := by
  apply (inverse _ _ _ _ _ span pos).mp
  omega

theorem renormalize (low high value offset bit : Nat)
    (h : offset ≤ low) (b : bit < 2)
    (a : low ≤ value) (c : value < high) :
    2*(low-offset) ≤ 2*(value-offset)+bit ∧
    2*(value-offset)+bit < 2*(high-offset) := by omega
end NeuralMDL

namespace NeuralMDL
-- If the charge B and the group expansion allowance hold, a rejected
-- member cannot strictly improve on the incumbent even with free rows.
theorem screen (B groups stream incumbent : Nat)
    (floor : B+30 ≤ 8*stream + 2*groups)
    (reject : incumbent ≤ (B+30-2*groups+7)/8 + 9) :
    incumbent ≤ stream+9 := by omega

theorem fastCalgary : (7582668 + 30 - 2 + 7)/8 = 947837 ∧
    621718 ≤ 947837 + 9 := by decide
end NeuralMDL

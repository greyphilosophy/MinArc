import Std

namespace Association

-- Count matching pairs in the two four-slot successor histories.
def hits (a b : List Nat) : Nat :=
  (a.flatMap fun x => b.filter fun y => x != 0 && x == y).length

theorem hits_bound (a b : List Nat) : hits a b ≤ a.length * b.length := by
  induction a with
  | nil => simp [hits]
  | cons x xs ih =>
    unfold hits at *
    simp only [List.flatMap_cons, List.length_append, List.length_cons, Nat.succ_mul]
    have h := List.length_filter_le (fun y => x != 0 && x == y) b
    omega

-- Quantized retrieval falls off in powers of two; at band 31 it vanishes.
def weight (gap : Nat) : Nat :=
  if gap / 256 < 31 then 2 ^ (30 - gap / 256) else 0

theorem forget (g : Nat) (h : 7936 ≤ g) : weight g = 0 := by
  unfold weight
  split <;> omega

theorem exact_match : weight 0 = 1073741824 := by decide

-- Numerator over 2*w for the retention schedule.
def clock (w i : Nat) := w + i

theorem ordered (w i j : Nat) (h : i < j) (k : j < w) :
    clock w i < clock w j ∧ clock w j < 2*w := by
  unfold clock
  omega

-- Scaled nonnegative coordinates. The gated interpolation preserves bounds.
def blend (d k old proposal : Nat) := k*old + (d-k)*proposal

theorem stable (d k x y cap : Nat) (hk : k ≤ d) (hx : x ≤ cap) (hy : y ≤ cap) :
    blend d k x y ≤ d*cap := by
  unfold blend
  have h := Nat.add_le_add (Nat.mul_le_mul_left k hx) (Nat.mul_le_mul_left (d-k) hy)
  rw [← Nat.add_mul, Nat.add_sub_of_le hk] at h
  exact h

def context (node : Nat) (inside late upper binary : Bool) :=
  node + 256*(inside.toNat + 2*late.toNat + 4*upper.toNat + 8*binary.toNat)

theorem bounded (n : Nat) (h : n < 256) (a b c d : Bool) :
    context n a b c d < 4096 := by
  cases a <;> cases b <;> cases c <;> cases d <;> simp [context] <;> omega

-- Scaled correction, with the learning-rate denominator absorbed into the state.
def update (old : Int) (target forecast : Nat) : Int :=
  old + (target : Int) - (forecast : Int)

theorem error_direction (old : Int) (t p : Nat) :
    (old < update old t p ↔ p < t) ∧ (update old t p < old ↔ t < p) := by
  unfold update
  omega

def cost (row : Nat × Nat) := 61369 + row.1 + row.2

theorem minimum (rows : List (Nat × Nat)) (winner : Nat × Nat)
    (member : winner ∈ rows)
    (checked : rows.all (fun r => decide (cost winner ≤ cost r)) = true) :
    winner ∈ rows ∧ ∀ r ∈ rows, cost winner ≤ cost r := by
  refine ⟨member, ?_⟩
  intro r hr
  exact of_decide_eq_true (List.all_eq_true.mp checked r hr)

end Association

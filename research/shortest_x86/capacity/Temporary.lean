import Std

namespace MinArc.Temporary

-- Product state. The auxiliary update may inspect the permanent learner,
-- but the permanent learner receives only its own predictions and history.
variable {S H : Type}
def step (base : S → Bool → S) (aux : S → H → Bool → H)
    (state : S × H) (bit : Bool) : S × H :=
  (base state.1 bit, aux state.1 state.2 bit)

theorem independent (base : S → Bool → S) (aux : S → H → Bool → H)
    (start : S × H) (bits : List Bool) :
    (bits.foldl (step base aux) start).1 = bits.foldl base start.1 := by
  induction bits generalizing start with
  | nil => rfl
  | cons b bs ih => exact ih (step base aux start b)

-- Dropping the head preserves the control's state even after more bits.
theorem retire (base : S → Bool → S) (aux : S → H → Bool → H)
    (start : S × H) (early late : List Bool) :
    late.foldl base (early.foldl (step base aux) start).1 =
      (early ++ late).foldl base start.1 := by
  rw [independent, List.foldl_append]

-- Folding changes that state. In exact arithmetic the mean minimizes
-- squared error to the two equally weighted corrections. Clear halves.
def loss (a b u : Int) := (u-(a+a))*(u-(a+a))+(u-(b+b))*(u-(b+b))

theorem foldOptimal (a b u : Int) : loss a b (a+b) ≤ loss a b u := by
  have h : 0 ≤ (u-a-b)*(u-a-b) := by
    by_cases s : 0 ≤ u-a-b
    · exact Int.mul_nonneg s s
    · have t : 0 ≤ -(u-a-b) := by omega
      simpa only [Int.neg_mul, Int.mul_neg, Int.neg_neg] using Int.mul_nonneg t t
  unfold loss
  simp only [Int.sub_eq_add_neg, Int.add_mul, Int.mul_add, Int.neg_mul, Int.mul_neg,
    Int.neg_neg, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm] at *
  omega

def grid := [[0,0,0,0],[1,0,0,0]] ++
  [0,1].flatMap fun b => [1,4].flatMap fun rate =>
    [1,2,3,4].flatMap fun e =>
      (List.range (if e == 4 then 1 else 2)).map fun f => [b,e,rate,f]

theorem unique : grid.length = 30 ∧ grid.Nodup := by decide

end MinArc.Temporary

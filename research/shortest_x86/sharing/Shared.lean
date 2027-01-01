import Init

namespace SharedCorrection

-- Normalized gradient components are scaled to integers in this model.
def dist (x y : Int) := (x-y)*(x-y)
theorem affinity (x y : Int) :
    dist x y = x*x + y*y - 2*(x*y) := by
  unfold dist
  simp only [Int.mul_sub, Int.sub_mul]
  rw [Int.mul_comm y x]
  omega

-- A common factor multiplies the sum of its assigned scores.
def dot (a : Int) (xs : List Int) := (xs.map (fun x => a*x)).sum
theorem factor (a : Int) (xs : List Int) : dot a xs = a * xs.sum := by
  unfold dot
  induction xs with
  | nil => simp
  | cons x xs ih => simp [Int.mul_add, ih]

-- A tied update in beta has matrix form eta * error * h * h^T
-- when expanded to the original coordinates (h is the indicator column).
theorem rankOne (beta step err score h : Int) :
    (beta + step*err*score)*h = beta*h + (step*err)*score*h := by
  rw [Int.add_mul]

-- Reindex both the key and the per-role rate. The correspondence is
-- extensional. Floating point sums are remeasured after every reorder.
def reindex (p : Fin 16 → Fin 16) (x : Fin 16 → Int) (j : Fin 16) := x (p j)

theorem permutation (p q : Fin 16 → Fin 16) (inv : ∀ i, p (q i) = i)
    (weights rates : Fin 16 → Int) (e : Int) (i : Fin 16) :
    reindex p weights (q i) + e * reindex p rates (q i) =
    weights i + e * rates i := by
  simp [reindex, inv]

theorem sharedError (y p a b : Int) :
    (y-p)*a + (y-p)*b = (y-p)*(a+b) := by rw [Int.mul_add]

theorem route (fails : Nat) : fails % 2 < 2 ∧ fails % 8 < 8 := by omega

def best : List Nat → Nat → Nat
  | [], c => c
  | x :: xs, c => min x (best xs c)

theorem joint (xs : List Nat) (c n : Nat) :
    n ≤ best xs c ↔ n ≤ c ∧ ∀ x ∈ xs, n ≤ x := by
  induction xs with
  | nil => simp [best]
  | cons a xs ih => simp [best, Nat.le_min, ih, and_left_comm]

theorem attained (xs : List Nat) (c : Nat) : best xs c ∈ c :: xs := by
  induction xs with
  | nil => simp [best]
  | cons a xs ih =>
    by_cases h : a ≤ best xs c
    · simp [best, Nat.min_eq_left h]
    · rw [best, Nat.min_eq_right (by omega)]
      simp only [List.mem_cons] at *
      exact ih.imp_right Or.inr

end SharedCorrection

namespace SharedCorrection

-- Block update for a context-by-role matrix. Only the selected context
-- moves. Inside a group every member receives the same delta.
def update (u v : Nat → Int) (i j : Nat) := u i * v j

theorem rankAtMostOne (u v : Nat → Int) (i k j l : Nat) :
    update u v i j * update u v k l = update u v i l * update u v k j := by
  unfold update
  ac_rfl

theorem inactive (u v : Nat → Int) (i j : Nat) (h : u i = 0) :
    update u v i j = 0 := by simp [update,h]

def order : Array Nat := #[2,6,3,15,0,1,5,12,4,11,7,9,8,14,10,13]
def inverse : Array Nat := #[4,5,0,2,8,6,1,10,12,11,14,9,7,15,13,3]
theorem measuredPermutation :
    ∀ i : Fin 16, order[inverse[i.val]!]! = i.val ∧
      inverse[order[i.val]!]! = i.val := by decide +kernel

-- Forward folding reads the current group before storing its result.
theorem noOverwrite (width i j : Nat) (hw : 1 ≤ width) (h : i < j) :
    i < width*j := by
  have := Nat.mul_le_mul_right j hw
  omega

end SharedCorrection

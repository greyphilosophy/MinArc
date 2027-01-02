import Std

namespace MinArc.Phases

def grid := [1,2,3,4].flatMap fun s =>
  [9,11].flatMap fun a => [7,6].flatMap fun b =>
    [0,65536,131072,262144].map fun t => [a,b,s,t]

theorem coverage : grid.length = 64 ∧ grid.Nodup := by decide

-- The decision at byte entry uses only preceding prediction/outcome pairs.
def misses (xs : List (Bool × Bool)) :=
  (xs.filter fun p => p.1 != p.2).length

def early (limit n pos : Nat) (xs : List (Bool × Bool)) :=
  if limit = 0 then pos < n / 4 else misses xs < limit

theorem monotone (xs ys : List (Bool × Bool)) :
    misses xs ≤ misses (xs ++ ys) := by
  simp [misses,List.filter_append]

theorem irreversible (limit n pos k : Nat) (xs ys : List (Bool × Bool))
    (late : ¬ early limit n pos xs) :
    ¬ early limit n (pos+k) (xs++ys) := by
  have h := monotone xs ys
  unfold early at *
  split <;> rename_i e <;> simp [e] at * <;> omega

-- Equal decoded histories and predictions imply identical phase choices.
theorem sync (limit n pos : Nat) (xs ys : List (Bool × Bool))
    (same : xs = ys) :
    early limit n pos xs ↔ early limit n pos ys := by rw [same]

-- Scaled by four. p is the individual forecast, q the mean.
theorem steering (s y p q : Int) :
    4*(y-p)+s*(p-q) = (4-s)*(y-p)+s*(y-q) := by
  simp only [Int.mul_sub, Int.sub_mul]
  omega

theorem convex (s : Nat) (h : s ∈ [1,2,3,4]) :
    0 < s ∧ 0 ≤ 4-s ∧ 4-s+s = 4 := by
  simp at h
  omega

-- The late rate cannot affect the first crossing for a given early trace.
instance (limit n pos : Nat) (xs : List (Bool × Bool)) : Decidable (early limit n pos xs) := by
  unfold early
  split <;> infer_instance

def rate (a b limit n pos : Nat) (xs : List (Bool × Bool)) :=
  if early limit n pos xs then a else b

theorem crossing (a b limit n pos : Nat) (xs ys : List (Bool × Bool))
    (adaptive : limit ≠ 0) (before : misses xs < limit)
    (after : limit ≤ misses (xs ++ ys)) :
    rate a b limit n pos xs = a ∧
    ∀ k zs, rate a b limit n (pos+1+k) (xs ++ ys ++ zs) = b := by
  have late : ¬ early limit n (pos+1) (xs ++ ys) := by
    simp [early, adaptive, Nat.not_lt.mpr after]
  constructor
  · simp [rate, early, adaptive, before]
  · intro k zs
    exact if_neg (irreversible limit n (pos+1) k (xs ++ ys) zs late)

end MinArc.Phases

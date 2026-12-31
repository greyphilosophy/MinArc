import Std

namespace Forum

-- Semantic contracts for the causal features. Arithmetic is mathematical.
def gate (g old candidate : Nat) :=
  (g * old + (256 - g) * candidate) / 256

theorem recurrentBound (g a b : Nat) (hg : g ≤ 256) (ha : a ≤ 128)
    (hb : b ≤ 128) : gate g a b ≤ 128 := by
  have h := Nat.mul_le_mul_left g ha
  have k := Nat.mul_le_mul_left (256-g) hb
  unfold gate
  omega

def projection (counts : Fin 256 → Int) (sign : Fin 256 → Bool) :=
  (List.finRange 256).foldl (fun s i =>
    s + (if sign i then counts i + 1 else -(counts i + 1))) (0 : Int)

def residual (localScore contextScore : Int) := localScore - contextScore

theorem commonShift (a b c : Int) :
    residual (a+c) (b+c) = residual a b := by
  unfold residual
  omega

def average (a w : Int) := a + (w-a).tdiv 16

theorem stationary (a : Int) : average a a = a := by
  simp [average]

def agreement (a b : Int) := max 0 (a+b)

theorem oppositeSilent (a : Int) : agreement a (-a) = 0 := by
  unfold agreement
  omega

def affine (a b r : Int) := ((1+r)*a-r*b) % 256

theorem progression (a d : Int) : affine (a+d) a 1 = (a+2*d)%256 := by
  unfold affine
  congr 1
  omega

theorem available (i lag : Nat) (h : 2*lag < i) (p : 0 < lag) :
    i-2*lag-1 < i ∧ i-lag < i ∧ i-2*lag < i := by omega

def minimum (rows : List (Nat × Nat × Nat)) (winner : Nat) : Bool :=
  rows.map Prod.fst == [0,1,2,4,8,16,31] &&
  rows.any (fun r => r.2.1 + r.2.2 == winner) &&
  rows.all (fun r => winner ≤ r.2.1 + r.2.2)

end Forum

namespace Forum

-- A true certificate supplies both an attaining row and a bound for every row.
theorem sound (rs : List (Nat × Nat × Nat)) (n : Nat)
    (h : minimum rs n = true) :
    (∃ r ∈ rs, r.2.1 + r.2.2 = n) ∧
    (∀ r ∈ rs, n ≤ r.2.1 + r.2.2) := by
  simp [minimum] at h ⊢
  exact ⟨h.1.2, h.2⟩

end Forum

example : Forum.minimum [(0, 700403, 2085), (1, 699776, 2512), (2, 703813, 2299), (4, 699985, 2231), (8, 695383, 2681), (16, 700029, 2515), (31, 698286, 3490)] 698064 = true := by decide


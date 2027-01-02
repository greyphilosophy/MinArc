import Std

namespace MinArc.Direct

-- p is the incumbent 15-bit forecast. The midpoint grid gives both
-- outcomes positive width even at an endpoint. Int.tdiv matches C++.
def adjust (p s : Int) : Int :=
  max 0 (min 32767 (p + (s*p*(32767-p)).tdiv (2^40)))

theorem safe (p s : Int) :
    0 < 2*adjust p s + 1 ∧ 2*adjust p s + 1 < 65536 := by
  have cap (x : Int) : 0 < 2 * max 0 (min 32767 x) + 1 ∧ 2 * max 0 (min 32767 x) + 1 < 65536 := by omega
  exact cap _

theorem identity (p : Int) (h : 0 ≤ p ∧ p ≤ 32767) : adjust p 0 = p := by
  simp only [adjust,Int.zero_mul,Int.zero_tdiv,Int.add_zero]
  omega

-- The three signed votes are bounded by 1024, the learned slopes by 16384.
theorem product (v w : Int) (a : -1024 ≤ v ∧ v ≤ 1024)
    (b : -16384 ≤ w ∧ w ≤ 16384) :
    -16777216 ≤ v*w ∧ v*w ≤ 16777216 := by
  by_cases h : 0 ≤ w
  · have := Int.mul_le_mul_of_nonneg_right a.1 h
    have h' := Int.mul_le_mul_of_nonneg_right a.2 h
    omega
  · have nh : 0 ≤ -w := by omega
    have := Int.mul_le_mul_of_nonneg_right a.1 nh
    have h' := Int.mul_le_mul_of_nonneg_right a.2 nh
    rw [Int.mul_neg,Int.mul_neg] at this h'
    omega

theorem scale (s x : Int) (a : -50331648 ≤ s ∧ s ≤ 50331648)
    (b : 0 ≤ x ∧ x ≤ 32767) :
    -1649267441664 ≤ s*x ∧ s*x ≤ 1649267441664 := by
  have := Int.mul_le_mul_of_nonneg_right a.1 b.1
  have h := Int.mul_le_mul_of_nonneg_right a.2 b.1
  omega

theorem noOverflow (s p : Int) (a : -50331648 ≤ s ∧ s ≤ 50331648)
    (b : 0 ≤ p ∧ p ≤ 32767) :
    -(2^63) ≤ s*p*(32767-p) ∧ s*p*(32767-p) < 2^63 := by
  have k := scale s p a b
  have h : 0 ≤ 32767-p := by omega
  have := Int.mul_le_mul_of_nonneg_right k.1 h
  have h' := Int.mul_le_mul_of_nonneg_right k.2 h
  omega

-- Forecast is evaluated before observing the current outcome. At each
-- event, the cached teacher supplies only its original p and file class.
structure Teacher (A : Type) where
  predict : A → Int
  learn : A → Bool → A

structure Adapter (B : Type) where
  evidence : B → Int
  learn : B → Int → Bool → B

variable {A B : Type}
def tape (a : Teacher A) (u : A) : List Bool → List (Int × Bool)
  | [] => []
  | y::ys => (a.predict u,y) :: tape a (a.learn u y) ys

def replay (b : Adapter B) (v : B) : List (Int × Bool) → List Int
  | [] => []
  | (p,y)::xs =>
    let q := adjust p (b.evidence v)
    q :: replay b (b.learn v q y) xs

def live (a : Teacher A) (b : Adapter B) (u : A) (v : B) : List Bool → List Int
  | [] => []
  | y::ys =>
    let q := adjust (a.predict u) (b.evidence v)
    q :: live a b (a.learn u y) (b.learn v q y) ys

theorem cacheExact (a : Teacher A) (b : Adapter B) (u : A) (v : B) (xs : List Bool) :
    replay b v (tape a u xs) = live a b u v xs := by
  induction xs generalizing u v with
  | nil => rfl
  | cons y ys ih => simp only [tape,replay,live,ih]

theorem causal (a : Teacher A) (b : Adapter B) (u : A) (v : B)
    (past xs ys : List Bool) (x y : Bool) :
    (live a b u v (past ++ x::xs)).take (past.length+1) =
    (live a b u v (past ++ y::ys)).take (past.length+1) := by
  induction past generalizing u v with
  | nil => simp [live]
  | cons z zs ih => simp only [List.cons_append,List.length_cons,live,List.take_succ_cons,ih]

end MinArc.Direct

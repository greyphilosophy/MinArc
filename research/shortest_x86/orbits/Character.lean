import OrbitGrid
namespace OrbitFilter
open Orbits OrbitGrid

-- Truncated real Dirichlet character filters for conductors three and four.
def chi (q n : Nat) : Int :=
  if n%q = 1 then 1 else if n%q = q-1 then -1 else 0

theorem periodic (q n : Nat) : chi q (n+q) = chi q n := by
  simp [chi]

def taps (q last : Nat) (scale : Int) :=
  (List.range last).map fun i => (scale * chi q (i+1)).tdiv (Int.ofNat (i+1))

theorem coefficients :
    taps 4 7 105 = [105,0,-35,0,21,0,-15] ∧
    taps 3 5 20 = [20,-10,0,5,-4] := by decide

-- At s=1, each nonzero tap is exactly scale * chi(n) / n.
theorem exactTap (q n : Nat) (s : Int) (h : (n : Int) ∣ s) :
    (s * chi q n).tdiv n * n = s * chi q n :=
  Int.tdiv_mul_cancel (by obtain ⟨k,rfl⟩ := h; exact ⟨k * chi q n, Int.mul_assoc _ _ _⟩)

def strong (s v : Int) : Prop := s < v ∨ v < -s

-- A dominant most recent tap makes strength an agreement test.
theorem agreement (s t b : Int) (lo : -s < t) (hi : t < s)
    (bit : b = 1 ∨ b = -1) :
    strong s (s*b+t) ↔ 0 < b*t := by
  unfold strong
  rcases bit with rfl | rfl <;> simp <;> omega

theorem four (b t : Int) (hb : b = 1 ∨ b = -1) (ht : -71 ≤ t ∧ t ≤ 71) :
    strong 105 (105*b+t) ↔ 0 < b*t := agreement _ _ _ (by omega) (by omega) hb

theorem three (b t : Int) (hb : b = 1 ∨ b = -1) (ht : -19 ≤ t ∧ t ≤ 19) :
    strong 20 (20*b+t) ↔ 0 < b*t := agreement _ _ _ (by omega) (by omega) hb

-- Equal recent bits can still route to separate rows.
theorem separates :
    strong 105 (105+35+21+15) ∧ ¬ strong 105 (105-35+21-15) := by
  unfold strong
  omega

theorem div8 (x : Int) : (2*x).tdiv 16 = x.tdiv 8 := by
  simp only [Int.tdiv_eq_ediv, Int.dvd_iff_emod_eq_zero, show Int.sign 16 = 1 by rfl, show Int.sign 8 = 1 by rfl, show Int.sign 4 = 1 by rfl]
  split <;> split <;> omega

theorem div4 (x : Int) : (2*x).tdiv 8 = x.tdiv 4 := by
  simp only [Int.tdiv_eq_ediv, Int.dvd_iff_emod_eq_zero, show Int.sign 16 = 1 by rfl, show Int.sign 8 = 1 by rfl, show Int.sign 4 = 1 by rfl]
  split <;> split <;> omega

def direct (x y : Int) :=
  let u := (x*x-y*y).tdiv 8 + x
  let v := (x*y).tdiv 4 + y
  if u*u+v*v ≤ 1024 then 1 else 0

-- The first two iterations always run inside the input disk.
-- Row labels 2,3 become 0,1. The third update cannot affect the label.
theorem collapse (x y : Int) (h : x*x+y*y ≤ 1024) :
    (iter 2 (x,y) 3 (0,0)).1 = direct x y + 2 := by
  have one : stepA 2 (x,y) (0,0) = (x,y) := by
    simp [stepA]
  simp only [iter, one, h, show (0:Int)*0+0*0 ≤ 1024 by decide, if_true, direct]
  simp only [stepA, Int.mul_assoc 2 x y, div8, div4]
  split <;> rfl

-- Check complete multiplicativity by reducing both factors to residues.
theorem multiplicative (q x y : Nat) (hq : q = 3 ∨ q = 4) :
    chi q (x*y) = chi q x * chi q y := by
  have small : ∀ a b : Fin q, chi q (a.val*b.val) = chi q a.val * chi q b.val := by
    rcases hq with rfl | rfl <;> decide
  have pos : 0 < q := by omega
  have e := small ⟨x%q, Nat.mod_lt x pos⟩ ⟨y%q, Nat.mod_lt y pos⟩
  unfold chi at *
  rw [Nat.mul_mod x y q]
  simpa only [Nat.mod_mod] using e

def bipolar (b : Bool) : Int := if b then 1 else -1

theorem compact3 (a b c d : Bool) :
    strong 20 (20*bipolar a - 10*bipolar b + 5*bipolar c - 4*bipolar d) ↔
    (a ^^ b) = true := by
  unfold strong
  cases a <;> cases b <;> cases c <;> cases d <;> decide

theorem compact4 (a b c d : Bool) :
    strong 105 (105*bipolar a - 35*bipolar b + 21*bipolar c - 15*bipolar d) ↔
    (a ^^ b ^^ (!(b ^^ c) && (c ^^ d))) = true := by
  unfold strong
  cases a <;> cases b <;> cases c <;> cases d <;> decide

-- Dilation does not require storage of the third and fourth signed taps.
theorem dilation (history : Nat → Bool) (stride : Nat) :
    strong 20 (20*bipolar (history 0) - 10*bipolar (history stride) +
      5*bipolar (history (3*stride)) - 4*bipolar (history (4*stride))) ↔
    (history 0 ^^ history stride) = true := compact3 _ _ _ _

-- Equal stream lengths allow strict dominance exactly on packed cost.
theorem sameStream (m p q : Nat) :
    price m p < price m q ↔ p < q := by unfold price; omega

-- A separate applicability test for an expert assigning probability
-- 3/4 to its prediction and 1/4 to the other bit, against fair coding.
-- Multiply the likelihood ratio by 2^(hits+misses) to avoid real logs.
def covers (hits misses bytes : Nat) :=
  2^(8*bytes+hits+misses) < 3^hits

theorem moreCost (h m b k : Nat) (e : covers h m (b+k)) : covers h m b := by
  unfold covers at *
  exact Nat.lt_of_le_of_lt (Nat.pow_le_pow_right (by decide : 0 < 2) (by omega)) e

theorem balanced (n b : Nat) : ¬ covers n n b := by
  unfold covers
  have h : 3^n ≤ 2^(n+n) := by
    rw [Nat.pow_add, ← Nat.mul_pow]
    exact Nat.pow_le_pow_left (by decide) n
  exact Nat.not_lt_of_le (Nat.le_trans h (Nat.pow_le_pow_right (by decide : 0 < 2) (by omega)))

theorem exampleBudget : covers 16 0 1 ∧ ¬ covers 16 0 2 := by
  unfold covers
  decide
end OrbitFilter

namespace OrbitFilter
open Orbits
-- A k-bit suffix is sufficient state for a bank of 2^k rows.
def suffix (k h : Nat) := h % (2^k)

theorem indexBound (k h : Nat) : suffix k h < 2^k :=
  Nat.mod_lt _ (Nat.pow_pos (by decide))

theorem update (k h bit : Nat) :
    suffix k (2*h+bit) = suffix k (2*suffix k h+bit) := by
  unfold suffix
  rw [Nat.add_mod, Nat.mul_mod]
  conv => rhs; rw [Nat.add_mod, Nat.mul_mod]
  simp only [Nat.mod_mod]

theorem newest (h b : Nat) (hb : b < 2) : suffix 1 (2*h+b) = b := by
  simp only [suffix, Nat.pow_one]
  omega

theorem discard (h : Nat) : suffix 0 h = 0 := by simp [suffix, Nat.mod_one]

-- Stream regression is affordable only when the packed saving exceeds it.
theorem trade (m p extra saved : Nat) :
    price (m+extra) p < price m (p+saved) ↔ extra < saved := by
  unfold price
  omega
end OrbitFilter

namespace OrbitFilter
-- A one-row learner never observes the other seven rows. This refinement
-- holds for any deterministic transition, including finite precision.
def bankStep {W X : Type} (learn : W → X → W) (bank : Fin 8 → W) (x : X) :=
  fun i : Fin 8 => if i = 0 then learn (bank 0) x else bank i

theorem eraseRows {W X : Type} (learn : W → X → W) (bank : Fin 8 → W)
    (xs : List X) :
    (xs.foldl (bankStep learn) bank) 0 = xs.foldl learn (bank 0) := by
  induction xs generalizing bank with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.foldl_cons, ih]
    rfl

theorem bytesRemoved : 8*16*4 - 16*4 = 448 := by decide
end OrbitFilter

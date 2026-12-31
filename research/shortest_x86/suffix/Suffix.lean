import Init

namespace Suffix

/-- The escape numerator is measured in the same units as the count mass.
    A singleton gets two half-units, a repeated symbol gets one. -/
def halfUnits (distinct singletons : Nat) := distinct + singletons

theorem escapeBounds (n s : Nat) (h : s ≤ n) :
    n ≤ halfUnits n s ∧ halfUnits n s ≤ 2*n := by
  unfold halfUnits
  omega

def aged (n : Nat) := (n+1)/2

theorem agePositive (n : Nat) (lo : 1 ≤ n) (hi : n ≤ 200) :
    1 ≤ aged n ∧ aged n ≤ 100 ∧ aged n ≤ n := by
  unfold aged
  omega

/-- Numerators before division. Scores from different suffixes are added
    at the leaves. Conditionalization takes place at the active prefix. -/
structure Mass where
  zero : Nat
  one : Nat

def add (x y : Mass) : Mass := ⟨x.zero+y.zero,x.one+y.one⟩
def total (x : Mass) := x.zero+x.one

theorem addTotal (x y : Mass) : total (add x y) = total x + total y := by
  simp only [add,total]
  omega

theorem overlap (x y : Mass) (h : 0 < y.one) : x.one < (add x y).one := by
  simp only [add]
  omega

def quantize (x : Mass) :=
  if total x = 0 then 2048 else min 4095 (4096*x.one / total x)

theorem bounded (x : Mass) : quantize x < 4096 := by
  unfold quantize
  split <;> omega

/-- Maximum allocations even if every suffix adds a new edge per byte. -/
theorem capacity (depth seen used : Nat) (before : seen < 2252812)
    (bound : used ≤ seen*(depth+1)) :
    used + (depth+1) < 1+2252812*(depth+1) := by
  have h := Nat.mul_le_mul_right (depth+1) before
  rw [Nat.succ_mul] at h
  omega

theorem prefixChildren (p : Nat) (h : p < 256) :
    2*p < 512 ∧ 2*p+1 < 512 := by omega

example : quantize (add ⟨3,1⟩ ⟨1,3⟩) = 2048 := by decide
example : quantize ⟨0,1⟩ = 4095 := by decide
example : aged 199 = 100 ∧ aged 1 = 1 := by decide
/-- The compact discount model uses count units of one quarter.
    Escape has weight two per distinct continuation. -/
def kept (totalCount kinds : Nat) := 4*totalCount - 3*kinds
def passed (kinds : Nat) := 8*kinds

theorem partition (n k : Nat) (valid : k ≤ n) (nonempty : 0 < k) :
    k ≤ kept n k ∧ kept n k + passed k = 4*n + 5*k ∧
    passed k < 4*n + 5*k := by
  unfold kept passed
  omega

/-- Equal discounts in score and denominator conserve mass across a
    suffix and its fallback. This excludes unequal-discount reference plans. -/
theorem conserve (scale discount n k esc : Nat) (d : discount ≤ scale)
    (valid : k ≤ n) :
    scale*n - discount*k + esc = scale*n + esc - discount*k := by
  have h := Nat.mul_le_mul d valid
  omega

def insert (seen : Bool) (old : Nat) :=
  if old == 0 then (seen,1) else (true,if seen then old else old+1)

theorem firstHit (n m : Nat) (hn : n ≠ 0) (hm : m ≠ 0) :
    (insert false n).2 = n+1 ∧ (insert (insert false n).1 m).2 = m := by
  simp [insert,hn,hm]

theorem novel (seen : Bool) : insert seen 0 = (seen,1) := by
  simp [insert]

def gate (order : Nat) (score : Int) := if order < 4 then score else 0

example : gate 3 (-7) = -7 ∧ gate 4 (-7) = 0 := by decide
example : kept 2 1 = 5 ∧ passed 1 = 8 := by decide

end Suffix

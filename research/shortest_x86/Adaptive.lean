import Std

namespace Adaptive
-- The low k bits record recent teacher mistakes, newest first.
def streak (history k : Nat) := decide (history % 2^k = 2^k - 1)
def update (history : Nat) (miss : Bool) :=
  (2*history + if miss then 1 else 0) % 2^32

theorem streak3 (h : Nat) (miss : Bool) :
    streak (update h miss) 3 = (miss && streak h 2) := by
  cases miss <;> simp [streak,update] <;> omega

theorem nested (h : Nat) (ok : streak h 8 = true) :
    streak h 5 = true ∧ streak h 3 = true := by
  simp [streak] at *
  omega

-- Multipliers are in sixteenths. A reset still permits the current update.
def keep (mask h : Nat) :=
  if mask.testBit 2 && streak h 8 then 0
  else if mask.testBit 1 && streak h 5 then 15 else 16
def rate (mask h : Nat) :=
  if mask.testBit 0 && streak h 3 then 24 else 16
def globalShare (mask h : Nat) :=
  if mask.testBit 4 && streak h 3 then 4 else 16

theorem reset (h : Nat) (ok : streak h 8 = true) :
    keep 31 h = 0 ∧ rate 31 h = 24 ∧ globalShare 31 h = 4 := by
  have t := (nested h ok).2
  have a : Nat.testBit 31 2 = true := by decide
  have b : Nat.testBit 31 4 = true := by decide
  simp [keep,rate,globalShare,t,ok,a,b]

theorem retained (m h : Nat) : keep m h ≤ 16 := by
  unfold keep
  split <;> simp
  split <;> decide

-- Bernoulli variance adjustment in units of 1/(8*d*d).
def gain (n d : Nat) := 9*d*d - 8*n*(d-n)
theorem gainCeiling (n d : Nat) : gain n d ≤ 9*d*d := Nat.sub_le _ _

-- For fixed code and payload, changing literal values in pre-existing
-- fixed-width fields incurs no additional bytes.
def total (main packed : Nat) := 1086 + packed + 37781 + main + 5702 + 18275
theorem crossover (a b c d : Nat) :
    total a b < total c d ↔ a+b < c+d := by unfold total; omega

def cheapest (x : Nat) (xs : List Nat) :=
  xs.contains x && xs.all fun y => decide (x ≤ y)

theorem measured (x : Nat) (xs : List Nat) (h : cheapest x xs = true) :
    x ∈ xs ∧ ∀ y ∈ xs, x ≤ y := by simpa [cheapest,List.all_eq_true] using h

end Adaptive

-- Compare-and-shift and subtract-and-shift test the same low 24 bits.
theorem filterTest (x : BitVec 32) :
    (x <<< 8 = 59392) ↔ ((x - 232) <<< 8 = 0) := by bv_decide

-- A successful partial write preserves the exclusive end. Below 4 GiB
-- neither address addition nor subtraction needs wider arithmetic.
theorem sendStep (ptr left written : Nat) (bound : ptr + left < 2^32)
    (ok : written ≤ left) :
    (ptr + written) % 2^32 + (left - written) % 2^32 = ptr + left := by
  rw [Nat.mod_eq_of_lt (show ptr+written < 2^32 by omega),
      Nat.mod_eq_of_lt (show left-written < 2^32 by omega)]
  omega

import Std

namespace Admission

-- Exact integer scores model the ordering of finite floating-point scores.
-- A common denominator can be dropped from a comparison.
def score (bias bucket : Int) := bias + bucket
def update (old residual rate : Int) := old + rate * residual

theorem learnedOrder (x y dx dy rate : Int) (h : x ≤ y) (e : dx ≤ dy)
    (r : 0 ≤ rate) : update x dx rate ≤ update y dy rate := by
  exact Int.add_le_add h (Int.mul_le_mul_of_nonneg_left e r)

def victim (a b : Nat) (value : Nat → Int) :=
  if value b < value a then b else a

def admit (new old : Int) : Bool := decide (old ≤ new)

theorem cheaper (a b : Nat) (v : Nat → Int) :
    v (victim a b v) = min (v a) (v b) := by
  unfold victim
  split <;> omega

theorem tie (a b : Nat) (v : Nat → Int) (h : v a = v b) :
    victim a b v = a := by simp [victim, h]

-- Among leaving the pair unchanged and replacing either member, this
-- maximizes retained score under the fixed scores at the decision.
def kept (x y fresh : Int) :=
  if admit fresh (min x y) then max x y + fresh else x+y

theorem optimalPair (x y z : Int) :
    kept x y z = max (x+y) (max (x+z) (y+z)) := by
  simp [kept, admit]
  split <;> omega

def write {α : Type} (m : Nat → α) (i : Nat) (x : α) (accept : Bool) :=
  fun j => if accept && decide (j = i) then x else m j

theorem reject {α : Type} (m : Nat → α) (i : Nat) (x : α) :
    write m i x false = m := by funext j; simp [write]

theorem unaffected {α : Type} (m : Nat → α) (i j : Nat) (x : α)
    (accept : Bool) (h : j ≠ i) : write m i x accept j = m j := by
  simp [write, h]

theorem coldSlot : 32 * (Nat.log2 1 + 1) + Nat.log2 1 + 1 = 33 := by
  have h : Nat.log2 1 < 1 := (Nat.log2_lt (by decide)).mpr (by decide)
  omega

theorem bucketBound (age uses : Nat) (a : age ≤ 22) (u : uses ≤ 22) :
    32*age+uses < 1024 := by omega

def partner (i : Nat) := 1 + ((i-1) ^^^ 2048)
theorem partnerCheck : (List.range 4096).all (fun j =>
    decide (1 ≤ partner (j+1) ∧ partner (j+1) ≤ 4096 ∧
      partner (j+1) ≠ j+1 ∧ partner (partner (j+1)) = j+1)) = true := by
  decide +kernel

theorem slotBound (cursor : Nat) :
    1 ≤ 1 + cursor % 4096 ∧ 1 + cursor % 4096 ≤ 4096 := by omega

end Admission

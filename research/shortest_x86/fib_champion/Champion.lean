import Std
namespace FibChampion

def alternate (p step : Nat) (soft : Bool) :=
  if (decide (p < 16384) == soft) then p+step else p-step

theorem valid (p step : Nat) (soft : Bool) (hp : p ≤ 32767)
    (hs : step ≤ min p (32767-p)) :
    alternate p step soft ≤ 32767 ∧ step ≤ p := by
  unfold alternate
  split <;> omega

structure State where
  last : Int
  vote : Bool

def learn (s : State) (d : Int) : State := ⟨d,decide (s.last+d > 0)⟩

theorem recurrence (s : State) (x y : Int) :
    (learn (learn s x) y).vote = true ↔ 0 < x+y := by simp [learn]

theorem skipped (s : State) : (learn (learn s 0) 0).vote = false := by
  simp [learn]

theorem optimalIfAdditive (s : State) (x y a b : Int) (h : a-b = x+y) :
    (if (learn (learn s x) y).vote then b else a) = min a b := by
  simp only [recurrence]
  split <;> omega

-- Exact likelihood comparison uses odd masses and common denominators.
theorem productFits (a b : Nat) (ha : a ≤ 32767) (hb : b ≤ 32767) :
    (2*a+1)*(2*b+1) < 2^32 := by
  have h := Nat.mul_le_mul (show 2*a+1 ≤ 65535 by omega)
    (show 2*b+1 ≤ 65535 by omega)
  omega

theorem productVote (a b c d : Nat) :
    (if a*c < b*d then b*d else a*c) = max (a*c) (b*d) := by
  split <;> omega

theorem neutral (a b : Nat) : (a*1 < b*1) ↔ a < b := by simp

def plans : List (Nat × Nat × Nat) :=
  ((List.range 13).map (· + 1)).flatMap fun s => [0,1].flatMap fun b => [0,1].map fun p => (s,b,p)

def price (main packed : Nat) := 42267 + 849 + 18253 + main + packed

theorem pays (m p : Nat) :
    price m p < price 493023 14781 ↔ m+p < 507804 := by
  unfold price
  omega

theorem retain (old candidate : Nat) : min old candidate ≤ old := by omega
end FibChampion

namespace FibChampion

def step (p shift : Nat) := min p (32767-p) / 2^shift

theorem stepBound (p shift : Nat) :
    step p shift ≤ min p (32767-p) := Nat.div_le_self _ _

theorem largerShiftsIdle (p shift : Nat) (h : 14 ≤ shift) :
    step p shift = 0 := by
  have pow : 2^14 ≤ (2:Nat)^shift := Nat.pow_le_pow_right (by decide) h
  exact Nat.div_eq_of_lt (by omega)

theorem positiveShiftsActive : ∀ s ∈ (List.range 13).map (· + 1),
    0 < step 16383 s := by decide

theorem strictVote (x y : Int) (h : x+y ≤ 0) (s : State) :
    (learn (learn s x) y).vote = false := by simp [learn, h]

theorem productSign (a b c d : Int) :
    a*c < b*d ↔ 0 < b*d - a*c := by omega
end FibChampion

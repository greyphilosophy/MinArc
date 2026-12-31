import Init

namespace AdaptiveRate

-- Rates are measured in eighths of 2^-13. Each function owns its state.
inductive Rule where
  | age | energy | error | agreement | warm | specialize

def bound (a : Int) := max (-64) (min 64 a)

def credit (prior dot : Int) :=
  bound (prior + if dot > 0 then 1 else if dot < 0 then -1 else 0)

def tenths (c : Int) := if c < 0 then -((-c)/10) else c/10

def gain (r : Rule) (row visits energy : Nat) (ema c : Int) : Int :=
  let base := 8 + tenths (bound c)
  match r with
  | .age => if visits < 64 then 16 else if visits < 1024 then 10 else 6
  | .energy => if energy < 16384 then 16 else if energy < 65536 then 10 else
               if energy < 131072 then 6 else 3
  | .error => if ema < 384 then 4 else if ema < 1024 then 7 else 11
  | .agreement => base
  | .warm => if visits < 128 then 16 else base
  | .specialize => if row = 0 then (base+1)/2 else base*2

theorem creditBound (c dot : Int) :
    -64 ≤ credit c dot ∧ credit c dot ≤ 64 := by
  unfold credit bound
  omega

theorem boundedGain (r : Rule) (row visits energy : Nat) (ema c : Int) :
    1 ≤ gain r row visits energy ema c ∧ gain r row visits energy ema c ≤ 28 := by
  have b : -64 ≤ bound c ∧ bound c ≤ 64 := by unfold bound; omega
  have h : -6 ≤ tenths (bound c) ∧ tenths (bound c) ≤ 6 := by
    unfold tenths
    split <;> omega
  cases r <;> simp only [gain]
  all_goals repeat first | omega | split

def step (w x err g : Int) :=
  max (-32767) (min 32767 (w + (x*err*g).tdiv 65536))

theorem clipped (w x err g : Int) :
    -32767 ≤ step w x err g ∧ step w x err g ≤ 32767 := by
  unfold step
  omega

-- Each shadow has its own discounted past cost. No current label is
-- available to the selector, and ties keep the earlier candidate.
def discount (old penalty : Nat) := old - old/2048 + penalty

theorem noWrap {a p : Nat} (ha : a ≤ 6291456) (hp : p ≤ 3072) :
    discount a p ≤ 6291456 := by
  unfold discount
  omega

def pick (loss : Nat → Nat) (a b : Nat) :=
  if loss b < loss a then b else a

def choose (loss : Nat → Nat) := pick loss (pick loss 0 1) 2

theorem best (loss : Nat → Nat) :
    choose loss < 3 ∧ ∀ i : Nat, i < 3 → loss (choose loss) ≤ loss i := by
  unfold choose pick
  split <;> split <;> constructor
  all_goals try omega
  all_goals
    intro i hi
    have hi' : i=0 ∨ i=1 ∨ i=2 := by omega
    rcases hi' with rfl|rfl|rfl <;> omega

-- All update rules are deterministic functions of the recovered sequence.
def run {S : Type} (predict : S → Nat) (learn : S → Bool → S) (s : S) :
    List Bool → List Nat
  | [] => []
  | y::ys => predict s :: run predict learn (learn s y) ys

theorem causal {S : Type} (predict : S → Nat) (learn : S → Bool → S)
    (s : S) (a b : List Bool) :
    run predict learn s (a++b) =
      run predict learn s a ++ run predict learn (a.foldl learn s) b := by
  induction a generalizing s with
  | nil => simp [run]
  | cons x xs ih => simp [run, ih]

-- The leading forecast has zero excess loss, so blending cannot divide by zero.
def weight (excess : Nat) :=
  if excess / 2048 < 16 then 32768 / 2^(excess/2048) else 0

theorem leaderWeight : weight 0 = 32768 := by decide

theorem blendRange (mass total : Nat) (m : 0 < mass)
    (lo : mass ≤ total) (hi : total ≤ 4095*mass) :
    1 ≤ (total + mass/2)/mass ∧ (total + mass/2)/mass ≤ 4095 := by
  constructor
  · rw [Nat.le_div_iff_mul_le m]
    omega
  · suffices (total + mass/2)/mass < 4096 by omega
    rw [Nat.div_lt_iff_lt_mul m]
    omega

-- A gain can be chosen after decoding a bit, but it only affects later forecasts.
theorem saturated (c d : Int) (hc : -64 ≤ c ∧ c ≤ 64) :
    (0 < d → c ≤ credit c d) ∧ (d < 0 → credit c d ≤ c) := by
  unfold credit bound
  split <;> first | omega | (split <;> omega)

end AdaptiveRate

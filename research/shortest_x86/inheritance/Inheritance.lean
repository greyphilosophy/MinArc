namespace Inheritance

inductive Policy where
  | keep | state | correction | both
  deriving DecidableEq

variable {V W T : Type}

-- The third component represents unselected state, including trained rows.
def carry (p : Policy) (zeroV : V) (zeroW : W) (prev file : Nat)
    (s : V × W × T) : V × W × T :=
  if prev = file then s else
    match p with
    | .keep => s
    | .state => (zeroV, s.2)
    | .correction => (s.1, zeroW, s.2.2)
    | .both => (zeroV, zeroW, s.2.2)

variable (p : Policy) (v : V) (w : W) (i j : Nat) (s : V × W × T)

theorem inside : carry p v w i i s = s := by simp [carry]
theorem legacy : carry .keep v w i j s = s := by simp [carry]
theorem preserve : (carry p v w i j s).2.2 = s.2.2 := by
  cases p <;> by_cases h : i = j <;> simp [carry,h]

theorem independent :
    carry .state v w i j (carry .correction v w i j s) = carry .both v w i j s ∧
    carry .correction v w i j (carry .state v w i j s) = carry .both v w i j s := by
  by_cases h : i = j <;> simp [carry,h]

-- Both sides process the same public file identifiers and decoded bits.
abbrev Memory (V W T : Type) := Nat × V × W × T

def step (v : V) (w : W) (p : Policy)
    (learn : V × W × T → Bool → V × W × T)
    (m : Memory V W T) (event : Nat × Bool) : Memory V W T :=
  (event.1, learn (carry p v w m.1 event.1 m.2) event.2)

theorem synchronized (a b : Memory V W T) (h : a = b)
    (learnA learnB : V × W × T → Bool → V × W × T)
    (same : ∀ x y, learnA x y = learnB x y) (events : List (Nat × Bool)) :
    events.foldl (step v w p learnA) a = events.foldl (step v w p learnB) b := by
  induction events generalizing a b with
  | nil => exact h
  | cons e es ih =>
    apply ih
    simp [step,h,same]

def price (main packed : Nat) := main + packed + (42267-4800) + 4573 + 18249 + 1080

theorem breakEven (m d gain cost : Nat) :
    price m (d+cost) < price (m+gain) d ↔ cost < gain := by
  unfold price
  omega

theorem nonRegression (old : Nat) (new : List Nat) :
    new.foldl Nat.min old ≤ old := by
  induction new generalizing old with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (ih _) (Nat.min_le_left old x)

def layouts := [Policy.keep,.state,.correction,.both].flatMap fun p =>
  [true,false].flatMap fun c => [0,87].map fun k => (p,c,k)

def keys := [false,true].flatMap fun single => layouts.map fun key => (single,key)

end Inheritance

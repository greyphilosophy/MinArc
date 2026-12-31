import Std

namespace Parsons

-- Five causal machines. Each state can include its own weights and context.
-- The oracle supplies only the teacher prediction, file and prior history.
structure Machine (S : Type) where
  predict : S → Nat → Nat
  update : S → Nat → Bool → S

abbrev State (S : Type) := Fin 5 → S
abbrev Menu := Fin 32
def enabled (m : Menu) (j : Fin 5) := m.val.testBit j.val

variable {S : Type}
structure Family (S : Type) where
  lstm : Machine S
  cache : Machine S
  ppm : Machine S
  mix : Machine S
  lanes : Machine S

def Family.atIndex (a : Family S) : Fin 5 → Machine S
  | 0 => a.lstm
  | 1 => a.cache
  | 2 => a.ppm
  | 3 => a.mix
  | 4 => a.lanes

-- The shared context may contain features computed before observing the label.
def advance (a : Family S) (m : Menu) (s : State S) (ctx : Nat) (y : Bool) : State S :=
  fun j => if enabled m j then (a.atIndex j).update (s j) ctx y else s j

def votes (a : Family S) (m : Menu) (s : State S) (ctx : Nat) :=
  fun j => if enabled m j then (a.atIndex j).predict (s j) ctx else 0

theorem disabled (a : Family S) (m : Menu) (s : State S) (ctx : Nat)
    (j : Fin 5) (h : enabled m j = false) (y : Bool) :
    advance a m s ctx y j = s j ∧ votes a m s ctx j = 0 := by
  simp [advance, votes, h]

def train (a : Family S) (m : Menu) (s : State S) (xs : List (Nat × Bool)) :=
  xs.foldl (fun st b => advance a m st b.1 b.2) s

theorem synchronized (a : Family S) (m : Menu) {s t : State S}
    {xs ys : List (Nat × Bool)} (init : s = t) (prefixEq : xs = ys) (ctx : Nat) :
    train a m s xs = train a m t ys ∧
    votes a m (train a m s xs) ctx = votes a m (train a m t ys) ctx := by
  subst t; subst ys; exact ⟨rfl,rfl⟩

-- A decoder preserving the interval invariant learns exactly the same state.
def follows (cut x : Nat) (y : Bool) : Prop :=
  if y then x ≤ cut else cut < x

theorem learnDecoded (a : Family S) (m : Menu) (s : State S)
    (ctx cut x : Nat) (y : Bool) (h : follows cut x y) :
    advance a m s ctx (decide (x ≤ cut)) = advance a m s ctx y := by
  have e : decide (x ≤ cut) = y := by
    cases y <;> simp_all [follows] <;> omega
  rw [e]

-- Abstract contracts for local computations. Bounds are independent of
-- how the finite precision activation, table and residual are implemented.
def clamp (limit : Nat) (z : Int) : Nat := min limit z.toNat
theorem cellBound (forget old input candidate : Int) :
    clamp 4095 (forget * old + input * candidate) ≤ 4095 := Nat.min_le_left _ _
def recall (key tag : Nat) (value : Int) := if key = tag then value else 0
theorem cacheMiss (k t : Nat) (v : Int) (h : k ≠ t) : recall k t v = 0 := by
  simp [recall,h]
def ppm (n₀ n₁ back : Nat) := (4096*n₁+back)/(1+n₀+n₁)
theorem escape (back : Nat) : ppm 0 0 back = back := by simp [ppm]
theorem mixBound (base residual : Int) : clamp 4095 (base+residual) < 4096 :=
  Nat.lt_succ_of_le (Nat.min_le_left _ _)
theorem laneBound (file : Fin 12) (bit : Fin 8) : 8*file.val + bit.val < 96 := by omega

theorem gap :
  444324+7467+40443+37361+17944+119+12 = 547670 ∧
  547670+13796+15 = 561481 ∧
  555044+12429+1195 = 561481+7187 ∧
  555044-547670 = 7187+187 ∧
  558950+14165 = 561481+11634 := by decide

end Parsons

namespace Parsons
variable {S : Type}
-- Each record holds the shared context, the interval code and the source bit.
-- The cut is recomputed from the causal state on each side.
structure Step where
  ctx : Nat
  code : Nat
  bit : Bool

def replay (a : Family S) (m : Menu) (cut : State S → Nat → Nat)
    (s : State S) (xs : List Step) : List Bool × State S :=
  match xs with
  | [] => ([],s)
  | z :: zs =>
    let b := decide (z.code ≤ cut s z.ctx)
    let tail := replay a m cut (advance a m s z.ctx b) zs
    (b :: tail.1,tail.2)

def valid (a : Family S) (m : Menu) (cut : State S → Nat → Nat)
    (s : State S) (xs : List Step) : Prop :=
  match xs with
  | [] => True
  | z :: zs => follows (cut s z.ctx) z.code z.bit ∧
      valid a m cut (advance a m s z.ctx z.bit) zs

theorem exactTrace (a : Family S) (m : Menu) (cut : State S → Nat → Nat)
    (s : State S) (xs : List Step) (ok : valid a m cut s xs) :
    replay a m cut s xs = (xs.map Step.bit,train a m s (xs.map fun z => (z.ctx,z.bit))) := by
  induction xs generalizing s with
  | nil => rfl
  | cons z zs ih =>
    obtain ⟨hz,hs⟩ := ok
    have h : decide (z.code ≤ cut s z.ctx) = z.bit := by
      cases e : z.bit <;> simp [follows,e] at hz <;> simp [hz]
    rw [replay,h,ih _ hs]
    rfl

theorem carryOnly (old price : Nat) (proved : Bool) :
    (if proved then min old price else old) ≤ old := by
  cases proved <;> simp [Nat.min_le_left]

end Parsons

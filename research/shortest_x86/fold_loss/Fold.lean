namespace FoldLoss

-- PR 171 indexes 256 cells. Restrict the active domain to b=16 or
-- b=256, including the file-group gate (none means no observation).
def index (p shift : Nat) := p / (2^shift)

theorem slots (p : Nat) (h : p < 32768) :
    index p 11 < 16 ∧ index p 7 < 256 := by
  unfold index
  simp only [show (2:Nat)^11 = 2048 by decide, show (2:Nat)^7 = 128 by decide]; omega

def cap (k : Int) := 32768*k
def clamp (c x : Int) := max (-c) (min c x)
def step (k b y p : Int) := clamp (cap k) (b + y*32768 - p)

-- The folded C++ update uses signed 32-bit temporaries. Bound both
-- addition and subtraction before the clamp.
theorem safe (k b y p : Int) (rate : k = 4096 ∨ k = 32768)
    (state : -(cap k) ≤ b ∧ b ≤ cap k) (bit : y = 0 ∨ y = 1)
    (forecast : 0 ≤ p ∧ p ≤ 32767) :
    -2147483648 ≤ b + y*32768 ∧ b + y*32768 ≤ 2147483647 ∧
    -2147483648 ≤ b + y*32768 - p ∧ b + y*32768 - p ≤ 2147483647 ∧
    -(cap k) ≤ step k b y p ∧ step k b y p ≤ cap k := by
  unfold step clamp
  unfold cap at *
  omega

abbrev Table := Nat → Int
def update (t : Table) (k : Int) (i : Option Nat) (y p : Int) : Table :=
  fun j => if some j = i then step k (t j) y p else t j

def agrees (n : Nat) (a b : Table) := ∀ j, j < n → a j = b j

-- The forecast evaluator may use any signed rounding rule, provided
-- the two implementations use the same rule and only read the chosen bin.
structure Event where
  slot : Option Nat
  bit : Int
  eval : Int → Int

def score (t : Table) (e : Event) :=
  e.eval (match e.slot with | none => 0 | some j => t j)

def replay (k : Int) (t : Table) : List Event → List Int
  | [] => []
  | e::es => score t e :: replay k (update t k e.slot e.bit (score t e)) es

theorem projected (n : Nat) (k : Int) (es : List Event)
    (valid : ∀ e ∈ es, ∀ i, e.slot = some i → i < n)
    (a b : Table) (h : agrees n a b) :
    replay k a es = replay k b es := by
  induction es generalizing a b with
  | nil => rfl
  | cons e es ih =>
    have eq : score a e = score b e := by
      unfold score
      cases hs : e.slot with
      | none => rfl
      | some i => simp [h i (valid e (by simp) i hs)]
    simp only [replay, eq]
    refine congrArg (List.cons _) (ih (fun x hx => valid x (by simp [hx])) _ _ ?_)
    intro i hi
    simp [update, h i hi]

-- Replacing the first-layer residual by the final one injects exactly
-- the difference of the two forecasts in fixed-point arithmetic.
theorem sharedError (y first final rate : Int) :
    (y-final)*rate = (y-first)*rate + (first-final)*rate := by
  rw [← Int.add_mul]
  congr 1
  omega

end FoldLoss

namespace FoldLoss
-- Measured packed costs treated as inputs. All exact folds have a
-- common main stream price. This is the strict packed budget for this run.
theorem exactBudget (packed : Nat) :
    493659 + packed + 61369 < 569445 ↔ packed ≤ 14416 := by omega

theorem exactFoldSavings :
    14536 - 14509 = 27 ∧ 493659 + 14509 + 61369 = 569445 + 92 := by decide
end FoldLoss

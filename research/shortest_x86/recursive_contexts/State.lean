import Joint

namespace Shtuka.State

-- A reversible relabeling lifts to an edit of predictor states.
structure Change (X : Type) where
  put : X → X
  get : X → X
  cancel : ∀ x, get (put x) = x

variable {X Y : Type}

def engine (X : Type) : Engine X (Change X) where
  pack e := e.put
  unpack e := e.get
  inverse e := e.cancel

def transport (e : Change X) (f : X → Bool → X) (x : X) (b : Bool) :=
  e.put (f (e.get x) b)

theorem conjugate (e : Change X) (f : X → Bool → X) (x : X) (b : Bool) :
    transport e f (e.put x) b = e.put (f x b) := by
  simp [transport, e.cancel]

-- A quotient need not be invertible. It must preserve observations and updates.
def traceOf (p : X → Nat) (f : X → Bool → X) (x : X) : List Bool → List Nat
  | [] => []
  | b :: bs => p x :: traceOf p f (f x b) bs

theorem quotientTrace (q : X → Y) (p : X → Nat) (r : Y → Nat)
    (f : X → Bool → X) (g : Y → Bool → Y)
    (obs : ∀ x, r (q x) = p x) (step : ∀ x b, g (q x) b = q (f x b))
    (x : X) (bs : List Bool) :
    traceOf r g (q x) bs = traceOf p f x bs := by
  induction bs generalizing x with
  | nil => rfl
  | cons b bs ih => simp only [traceOf, obs, step, ih]

theorem suffixStep (x b : Nat) :
    (2 * (x % 65536) + b) % 65536 = (2*x+b) % 65536 ∧
    (2 * (x % 1024) + b) % 1024 = (2*x+b) % 1024 := by
  constructor <;>
    rw [Nat.add_mod, Nat.mul_mod, Nat.mod_mod, ← Nat.mul_mod, ← Nat.add_mod]

def twice : Change Nat where
  put x := 2*x
  get x := x/2
  cancel := by intro x; omega

theorem fits (x : Nat) (h : x < 65536) : twice.put x < 2^32 := by
  change 2*x < 4294967296
  omega

def turn : Change Nat where
  put x := 8*(x/8) + (x+1)%8
  get x := 8*(x/8) + (x+7)%8
  cancel := by intro x; omega

theorem generated (n x : Nat) :
    undo (engine Nat) (List.replicate n turn)
      (build (engine Nat) x (List.replicate n turn)) = x :=
  reversible _ _ _

theorem canonical (key : X → Y) (run : Y → List Nat) (a b : X)
    (h : key a = key b) : run (key a) = run (key b) :=
  congrArg run h

-- Same trace does not mean same linked price.
theorem retainCheaper (x y : Nat) : min x y ≤ x ∧ min x y ≤ y := by omega

-- Manifest order, both picture encodings. All three loaders are feasible.
def bases : List Nat := [571290, 571320, 571342, 571385, 571355, 571401, 571384, 571390, 571385, 571407, 571339, 571379, 571348, 571391, 571340, 571379, 571356, 571400, 571273, 571308, 571265, 571299, 571308, 571353, 571279, 571319, 571319, 571358, 571283, 571332, 571322, 571363, 571288, 571344, 571322, 571363, 571333, 571368, 571358, 571388, 571292, 571318]

theorem measured : 571265 ∈ bases ∧ bases.all (fun n => decide (571265 ≤ n)) = true := by
  decide

theorem minimum (n k : Nat) (hn : n ∈ bases) (hk : k ∈ [0,6,7]) :
    571265 - 7 = (571258 : Nat) ∧ 571258 ≤ n - k := by
  have h : 571265 ≤ n := of_decide_eq_true (List.all_eq_true.mp measured.2 n hn)
  simp at hk
  omega

end Shtuka.State

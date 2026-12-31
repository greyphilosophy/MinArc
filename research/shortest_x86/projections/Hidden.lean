import Std
namespace Hidden

-- Signed fixed-point coordinates. z is twice the preactivation.
inductive Gate where
  | clip | oriented | soft
deriving DecidableEq

structure Edge where
  left : Fin 15
  right : Fin 15
  halfSteps : Int
  small : -2 ≤ halfSteps ∧ halfSteps ≤ 2
  distinct : left ≠ right

def project (v : Fin 15 → Int) (a b : Fin 15) (k : Int) :=
  2 * v a + k * v b

theorem disconnected (v : Fin 15 → Int) (a b c : Fin 15) :
    project v a b 0 = project v a c 0 := by simp [project]

theorem exchange (v : Fin 15 → Int) (a b : Fin 15) :
    project v a b 2 = project v b a 2 := by unfold project; omega

theorem difference (v : Fin 15 → Int) (a b : Fin 15) :
    project v a b (-2) = -project v b a (-2) := by unfold project; omega

-- At scale one, an activation is represented as a numerator/denominator.
def activate (g : Gate) (positive : Bool) (z : Int) : Int × Int :=
  match g with
  | .clip => (max (-4) (min 4 z), 2)
  | .oriented => (if positive then z.natAbs else -(z.natAbs:Int), 2)
  | .soft => (z, 2 + z.natAbs)

theorem boundedClip (s : Bool) (z : Int) :
    -4 ≤ (activate .clip s z).1 ∧ (activate .clip s z).1 ≤ 4 := by
  simp only [activate]; omega

theorem orientedEven (s : Bool) (z : Int) :
    activate .oriented s z = activate .oriented s (-z) := by simp [activate]

theorem boundedSoft (s : Bool) (z : Int) :
    ((activate .soft s z).1.natAbs:Int) < (activate .soft s z).2 := by
  simp only [activate]; omega

-- One singleton per channel, both directed half weights per ordered pair,
-- and a fixed orientation for sums and differences.
theorem menu : 3*(15 + 2*15*14 + 2*(15*14/2)) = 1935 := by decide

def append (v : Fin 15 → Int) (s : Bool) (g : Gate) (e : Edge) :=
  activate g s (project v e.left e.right e.halfSteps)

theorem causal (v w : Fin 15 → Int) (s : Bool) (g : Gate) (e : Edge)
    (l : v e.left = w e.left) (r : v e.right = w e.right) :
    append v s g e = append w s g e := by simp [append,project,l,r]

-- The selected input pair is the base and PPM minus the base.
theorem selected (base ppm : Int) (positive : Bool) :
    activate .oriented positive (2 * base + 2 * (ppm - base)) =
      activate .oriented positive (2 * ppm) := by
  congr 1
  omega

def readout (row : Fin 16 → Int) (value : Int) :=
  (List.finRange 16).map (fun i => row i * value) |>.sum

theorem initial (v : Int) : readout (fun _ => 0) v = 0 := by
  simp [readout, List.finRange]

def price (packed main : Nat) := 1001+85+packed+main+4573+37781+18275-4
theorem strictGain (a b x y : Nat) :
    price a b < price x y ↔ a+b < x+y := by unfold price; omega

end Hidden

namespace Hidden

-- The final scale is common to every gate. Denominators stay positive.
def unit (g : Gate) (s : Bool) (z : Int) : Int × Int :=
  let u := activate g s z
  (u.1, 4*u.2)

theorem denominator (g : Gate) (s : Bool) (z : Int) : 0 < (unit g s z).2 := by
  cases g <;> simp [unit, activate] <;> omega

-- Abstract the per-row learning rate and decoded error as a signed step.
def update (row step : Fin 16 → Int) (x : Int) := fun i => row i + step i * x

theorem flipConnection (row step : Fin 16 → Int) (x : Int) :
    update (fun i => -row i) step (-x) = fun i => -(update row step x i) := by
  funext i
  simp [update, Int.mul_neg, Int.neg_add]

theorem flipReadout (row : Fin 16 → Int) (x : Int) :
    readout (fun i => -row i) (-x) = readout row x := by
  simp [readout, Int.neg_mul, Int.mul_neg]

theorem sync (r t a b : Fin 16 → Int) (x y : Int)
    (hr : r = t) (ha : a = b) (hx : x = y) :
    readout r x = readout t y ∧ update r a x = update t b y := by
  subst t; subst b; subst y; simp
end Hidden

namespace Hidden
def prices := [price 13208 496410, price 13231 496404, price 13218 496391, price 13216 496405, price 13241 496381]
def best := 571320
theorem minimum : best ∈ prices ∧ ∀ n ∈ prices, best ≤ n := by decide
end Hidden

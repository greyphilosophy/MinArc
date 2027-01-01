import Std

namespace ObjGradient
/- Formal derivatives at zero in natural units. For shift t*x the
normalizer is (s-p)+p exp(t*x). Store value, first and second derivative.
Log derivatives are represented with denominators value and value².
The linear outcome term -y*t*x has zero second derivative. -/
structure Jet where
  value : Int
  slope : Int
  accel : Int

def expZero (x : Int) : Jet := ⟨1,x,x*x⟩
def normal (s p x : Int) : Jet :=
  let e := expZero x
  ⟨s-p+p*e.value, p*e.slope, p*e.accel⟩
def gradient (s p y x : Int) := (p-s*y)*x
def curvature (s p x : Int) := p*(s-p)*(x*x)

theorem first (s p y x : Int) :
    (normal s p x).slope - (normal s p x).value*(y*x) = gradient s p y x := by
  simp [normal, expZero, gradient, Int.sub_mul, Int.mul_assoc]

theorem second (s p x : Int) :
    (normal s p x).value*(normal s p x).accel -
    (normal s p x).slope*(normal s p x).slope = curvature s p x := by
  simp [normal, expZero, curvature, Int.mul_sub, Int.mul_assoc,
    Int.mul_comm, Int.mul_left_comm]

theorem bounds (s p x : Int) (hp : 0 ≤ p) (hs : p ≤ s) :
    0 ≤ curvature s p x ∧ 4 * curvature s p x ≤ s*s*(x*x) := by
  have sq (z : Int) : 0 ≤ z*z := by
    cases Int.le_total 0 z with
    | inl h => exact Int.mul_nonneg h h
    | inr h => exact Int.mul_nonneg_of_nonpos_of_nonpos h h
  have h := sq (s-(p+p))
  simp only [Int.add_mul, Int.mul_add, Int.mul_sub, Int.sub_mul, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm] at h
  have h' : 4 * (p * (s-p)) ≤ s*s := by
    rw [show (4:Int) = 1+1+1+1 from rfl]
    simp only [Int.add_mul, Int.one_mul, Int.mul_sub, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
    omega
  exact ⟨Int.mul_nonneg (Int.mul_nonneg hp (by omega)) (sq x),
    by simpa only [curvature, Int.mul_assoc] using Int.mul_le_mul_of_nonneg_right h' (sq x)⟩

-- Twice the quadratic loss change scaled by (256*s)^2, step in 1/256 units.
def change (s g h step : Int) := 512*s*g*step+h*step*step

theorem finiteDescent (s g h step remainder actual : Int)
    (model : actual ≤ change s g h step + remainder)
    (margin : change s g h step < -remainder) : actual < 0 := by omega

theorem roundedMinimum (s g h k : Int) (positive : 0 ≤ h)
    (lo : -h ≤ 512*s*g + 2*h*k) (hi : 512*s*g + 2*h*k ≤ h)
    (d : Int) : change s g h k ≤ change s g h (k+d) := by
  have factor : 0 ≤ (512*s*g + 2*h*k + h*d)*d := by
    by_cases hz : d = 0
    · simp [hz]
    cases Int.le_total 0 d with
    | inl hd =>
      have h1 := Int.mul_le_mul_of_nonneg_left (show 1 ≤ d by omega) positive
      exact Int.mul_nonneg (by omega) hd
    | inr hd =>
      have h1 := Int.mul_le_mul_of_nonneg_left (show d ≤ -1 by omega) positive
      have h2 : h * (-1) = -h := by simp
      exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) hd
  rw [show (2:Int) = 1+1 from rfl] at factor
  simp only [Int.add_mul, Int.one_mul] at factor
  simp only [change, Int.mul_add, Int.add_mul, Int.mul_assoc,
    Int.mul_comm, Int.mul_left_comm] at *
  omega

def net (main extra : Nat) := main + extra

theorem profitable (base main extra : Nat) :
    net main extra < base ↔ extra < base-main := by unfold net; omega

theorem insufficient (old : List Nat) (base main extra : Nat)
    (floor : ∀ n ∈ old, base ≤ n) (win : extra < base-main) :
    ∀ n ∈ old, net main extra < n := by
  intro n hn
  exact Nat.lt_of_lt_of_le ((profitable base main extra).mpr win) (floor n hn)

end ObjGradient

namespace ObjGradient

-- A common denominator at each decision cancels. This checks strict
-- improvement in block likelihood, independent of rounding to whole bytes.
structure Mass where
  old : Nat
  new : Nat

def likelihood (pick : Mass → Nat) : List Mass → Nat
  | [] => 1
  | a::xs => pick a * likelihood pick xs

theorem appendLikelihood (pick : Mass → Nat) (xs ys : List Mass) :
    likelihood pick (xs ++ ys) = likelihood pick xs * likelihood pick ys := by
  induction xs with
  | nil => simp [likelihood]
  | cons x xs ih => simp [likelihood, ih, Nat.mul_assoc]

theorem blockDescent (xs ys : List Mass)
    (a : likelihood Mass.old xs < likelihood Mass.new xs)
    (b : likelihood Mass.old ys ≤ likelihood Mass.new ys)
    (c : 0 < likelihood Mass.old ys) :
    likelihood Mass.old (xs ++ ys) < likelihood Mass.new (xs ++ ys) := by
  rw [appendLikelihood, appendLikelihood]
  exact Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_right a c)
    (Nat.mul_le_mul_left _ b)

-- Round-trip evidence for a new direction can defeat a finite catalogue
-- even if the continuous approximation gives the wrong order.
structure Trial where
  g : Int
  h : Int
  k : Int
  main : Nat
  tail : Int

def valid (t : Trial) : Bool :=
  decide (0 ≤ t.h ∧ -32 ≤ t.k ∧ t.k ≤ 32 ∧
    -t.h ≤ 512*65536*t.g + 2*t.h*t.k ∧
    512*65536*t.g + 2*t.h*t.k ≤ t.h)

theorem certifiedStep (t : Trial) (ok : valid t = true) (j : Int) :
    change 65536 t.g t.h t.k ≤ change 65536 t.g t.h j := by
  simp only [valid, decide_eq_true_eq] at ok
  have h := roundedMinimum 65536 t.g t.h t.k ok.1 ok.2.2.2.1 ok.2.2.2.2 (j-t.k)
  rwa [show t.k + (j-t.k) = j by omega] at h

end ObjGradient

namespace ObjGradient

-- A gradient over the frozen trace is the sum of per-event slopes.
-- No dependence on later learned weights is differentiated here.
structure Event where
  p : Int
  y : Int
  x : Int

def slope (s : Int) (e : Event) :=
  (normal s e.p e.x).slope - (normal s e.p e.x).value*(e.y*e.x)

theorem traceGradient (s : Int) (xs : List Event) :
    (xs.map (slope s)).sum =
    (xs.map (fun e => gradient s e.p e.y e.x)).sum := by
  induction xs with
  | nil => rfl
  | cons e es ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    rw [slope, first]

-- If even one move beats the measured control including the added reader,
-- keeping only zero activation cannot minimize over this enlarged menu.
theorem directionWitness (base main extra : Nat) (ok : extra < base-main) :
    ¬ (∀ n ∈ [base,net main extra], base ≤ n) := by
  intro h
  have lower := h (net main extra) (by simp)
  have upper := (profitable base main extra).mpr ok
  omega

end ObjGradient

import Std

/-!
A one-step tangent identity for an online learner, followed by a closed
form solution of the separable penalized local rate model. Integer scalars
are used for the algebra. The supplied derivatives and gradients are external
inputs. Rounding, clipping of probabilities, arithmetic coding and native
reader size are outside the differentiable surrogate.
-/
namespace Rates

-- w' = w + r*(y-f(w))*x.  f and df denote value and local slope at w.
-- x and y are held fixed. dw,dr are perturbations of w and r.
def tangent (f df x y r dw dr : Int) :=
  dw + dr * (y-f) * x - r * df * dw * x

-- a is the incoming adjoint on w'. b is the direct adjoint on f(w).
def reverseW (df x r a b : Int) := a + (b - a*r*x)*df
def reverseR (f x y a : Int) := a*(y-f)*x

theorem adjoint (f df x y r a b dw dr : Int) :
    a*tangent f df x y r dw dr + b*(df*dw) =
      reverseW df x r a b * dw + reverseR f x y a * dr := by
  simp only [tangent, reverseW, reverseR, Int.mul_sub, Int.sub_mul,
    Int.mul_add, Int.add_mul, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
  omega

-- Offset d = q-8; the menu q in [0,16] is d in [-8,8].
def objective (g h d : Int) := g*d + h*d*d

def near (g h : Int) := (h-1-g)/(h+h)
def offset (g h : Int) := max (-8) (min 8 (near g h))
def choose (g h : Int) : Nat := (offset g h + 8).toNat

theorem factor (g h d e : Int) :
    objective g h e - objective g h d = (e-d)*(g + h*d + h*e) := by
  simp only [objective, Int.sub_mul, Int.mul_sub, Int.add_mul, Int.mul_add, Int.mul_assoc, Int.mul_comm,
    Int.mul_left_comm]
  omega

-- The signs of the two adjacent differences suffice, including at the endpoints.
def Bracket (g h d : Int) : Prop :=
  -8 ≤ d ∧ d ≤ 8 ∧
    (-8 < d → g + h*d + h*d ≤ h) ∧
    (d < 8 → -h ≤ g + h*d + h*d)

theorem bracket_best {g h d : Int} (hh : 0 < h) (hb : Bracket g h d)
    (e : Int) (left : -8 ≤ e) (right : e ≤ 8) :
    objective g h d ≤ objective g h e := by
  obtain ⟨_,_,hl,hr⟩ := hb
  rcases Int.lt_trichotomy d e with he|he|he
  · have l := hr (by omega)
    have t := Int.mul_le_mul_of_nonneg_left (show d+1 ≤ e by omega)
      (show 0 ≤ h by omega)
    rw [Int.mul_add, Int.mul_one] at t
    have pos := Int.mul_nonneg (show 0 ≤ e-d by omega)
      (show 0 ≤ g + h*d + h*e by omega)
    rw [← factor] at pos
    omega
  · rw [he]; exact Int.le_refl _
  · have l := hl (by omega)
    have t := Int.mul_le_mul_of_nonneg_left (show e+1 ≤ d by omega)
      (show 0 ≤ h by omega)
    rw [Int.mul_add, Int.mul_one] at t
    have pos := Int.mul_nonneg (show 0 ≤ d-e by omega)
      (show 0 ≤ -(g + h*d + h*e) by omega)
    rw [Int.mul_neg, ← Int.neg_mul, Int.neg_sub, ← factor] at pos
    omega

theorem solve_bracket (g : Int) {h : Int} (hh : 0 < h) :
    Bracket g h (offset g h) := by
  have hp : 0 < h+h := by omega
  have low : near g h * (h+h) ≤ h-1-g :=
    (Int.le_ediv_iff_mul_le hp).mp (Int.le_refl _)
  have high : h-1-g < (near g h + 1) * (h+h) :=
    (Int.ediv_lt_iff_lt_mul hp).mp (show near g h < near g h + 1 by omega)
  rw [Int.mul_add, Int.mul_comm (near g h)] at low
  rw [Int.add_mul, Int.one_mul, Int.mul_add, Int.mul_comm (near g h)] at high
  have bounds : -8 ≤ offset g h ∧ offset g h ≤ 8 := by unfold offset; omega
  refine ⟨bounds.1,bounds.2,?_,?_⟩
  · intro hu
    have hle : offset g h ≤ near g h := by unfold offset at *; omega
    have := Int.mul_le_mul_of_nonneg_left hle (show 0 ≤ h by omega)
    omega
  · intro hu
    have hle : near g h ≤ offset g h := by unfold offset at *; omega
    have := Int.mul_le_mul_of_nonneg_left hle (show 0 ≤ h by omega)
    omega

theorem choose_ok (g : Int) {h : Int} (hh : 0 < h) :
    choose g h ≤ 16 ∧ Bracket g h (↑(choose g h)-8) := by
  have hb := solve_bracket g hh
  have l := hb.1
  have u := hb.2.1
  unfold choose
  have eq : ((offset g h + 8).toNat : Int) - 8 = offset g h := by omega
  rw [eq]
  exact ⟨by omega,hb⟩

structure RateRow where
  gradient : Int
  q : Nat
  deriving Repr, DecidableEq

def rateCost (h : Int) (r : RateRow) := objective r.gradient h (↑r.q-8)
def total (h : Int) (rs : List RateRow) := (rs.map (rateCost h)).sum

def Valid (r : RateRow) := r.q ≤ 16

def Optimal (h : Int) (rs : List RateRow) : Prop :=
  0 < h ∧ (∀ r ∈ rs, Valid r) ∧
  ∀ alt : List RateRow, alt.map RateRow.gradient = rs.map RateRow.gradient →
    (∀ r ∈ alt, Valid r) → total h rs ≤ total h alt

theorem pointwise {h : Int} (hh : 0 < h) (rs : List RateRow)
    (hb : ∀ r ∈ rs, Bracket r.gradient h (↑r.q-8)) :
    Optimal h rs := by
  refine ⟨hh,?_,?_⟩
  · intro r hr
    have u := (hb r hr).2.1
    unfold Valid
    omega
  · induction rs with
    | nil =>
      intro alt he _
      simp only [List.map_nil,List.map_eq_nil_iff] at he
      rw [he]
      exact Int.le_refl _
    | cons x xs ih =>
      intro alt he hv
      cases alt with
      | nil => simp at he
      | cons y ys =>
        simp only [List.map_cons, List.cons.injEq] at he
        have hl := hb x (by simp)
        have hy : y.q ≤ 16 := hv y (by simp)
        have hc : rateCost h x ≤ rateCost h y := by
          unfold rateCost
          rw [he.1]
          exact bracket_best hh hl _ (by omega) (by omega)
        have ht := ih (fun r hr => hb r (by simp [hr])) ys he.2
          (fun r hr => hv r (by simp [hr]))
        exact Int.add_le_add hc ht

def solve (h : Int) (gs : List Int) : List RateRow :=
  gs.map (fun g => ⟨g, choose g h⟩)

theorem solve_optimal {h : Int} (hh : 0 < h) (gs : List Int) :
    Optimal h (solve h gs) := by
  apply pointwise hh
  intro r hr
  obtain ⟨g,_,hgr⟩ := List.mem_map.mp hr
  subst r
  exact (choose_ok g hh).2

def checkRates (h : Int) (rs : List RateRow) :=
  decide (0 < h) && rs.all (fun r => r.q == choose r.gradient h)

theorem checkedRates {h : Int} {rs : List RateRow} (hcheck : checkRates h rs = true) :
    Optimal h rs := by
  simp only [checkRates, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    beq_iff_eq] at hcheck
  apply pointwise hcheck.1
  intro r hr
  rw [hcheck.2 r hr]
  exact (choose_ok r.gradient hcheck.1).2

end Rates

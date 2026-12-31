import Init

namespace Screening

-- Integer arithmetic after scaling a window to a common denominator.
-- Each panel has one sample per stratum. Weights are full stratum lengths.
def weighted (rows : List (Nat × Int)) : Int :=
  (rows.map (fun r => (r.1 : Int) * r.2)).sum

theorem constantRate (lengths : List Nat) (rate : Int) :
    weighted (lengths.map (fun n => (n,rate))) = (lengths.sum : Int)*rate := by
  induction lengths with
  | nil => simp [weighted]
  | cons n ns ih =>
    simp [weighted] at ih
    simp [weighted, ih, Int.add_mul]

-- The weighted error is additive even when residuals have different signs.
theorem weightedError (rows : List (Nat × Int × Int)) :
    weighted (rows.map (fun r => (r.1,r.2.1 - r.2.2))) =
      weighted (rows.map (fun r => (r.1,r.2.1))) -
      weighted (rows.map (fun r => (r.1,r.2.2))) := by
  induction rows with
  | nil => simp [weighted]
  | cons x xs ih =>
    simp [weighted] at ih
    simp [weighted, ih, Int.mul_sub]
    omega

-- Byte-aligned windows measured in groups of eight. The warmup is outside
-- the scored region. No quarter borrows warmup from an earlier quarter.
theorem window (width n : Nat) (fits : n ≤ width) :
    let skip := (width-n)/2
    min 1024 skip ≤ skip ∧ skip+n ≤ width := by
  dsimp
  omega

-- Scores in four times the common fixed-point unit avoid dividing the mean.
def radius (total x : Int) := max (total-4*x) (4*x-total)
def lower (a b c d : Int) :=
  let t := a+b+c+d
  t - max (max (radius t a) (radius t b)) (max (radius t c) (radius t d))

theorem onePanel (t x limit : Int) (h : radius t x ≤ limit) :
    t - limit ≤ 4*x := by
  have hx := Int.le_trans (Int.le_max_left (t-4*x) (4*x-t)) h
  omega

theorem conservative (a b c d : Int) :
    lower a b c d ≤ 4*a ∧ lower a b c d ≤ 4*b ∧
    lower a b c d ≤ 4*c ∧ lower a b c d ≤ 4*d := by
  unfold lower
  refine ⟨onePanel _ _ _ ?_, onePanel _ _ _ ?_, onePanel _ _ _ ?_, onePanel _ _ _ ?_⟩
  · exact Int.le_trans (Int.le_max_left _ _) (Int.le_max_left _ _)
  · exact Int.le_trans (Int.le_max_right _ _) (Int.le_max_left _ _)
  · exact Int.le_trans (Int.le_max_left _ _) (Int.le_max_right _ _)
  · exact Int.le_trans (Int.le_max_right _ _) (Int.le_max_right _ _)

theorem stable (x : Int) : lower x x x x = 4*x := by
  simp only [lower, radius]
  omega

-- Relative packed costs may be negative. Both layout effects and reader
-- estimation error must be accounted for before claiming an actual win.
def net (mainSaving basePacked newPacked : Int) :=
  mainSaving - (newPacked-basePacked)

theorem charge (baseMain newMain basePacked newPacked fixed : Int) :
    net (baseMain-newMain) basePacked newPacked =
    (baseMain+basePacked+fixed) - (newMain+newPacked+fixed) := by
  unfold net
  omega

theorem sufficient (lo realSaving basePacked estimate actual slack : Int)
    (payload : lo ≤ realSaving) (cost : actual ≤ estimate + slack)
    (advance : 0 < net lo basePacked estimate - slack) :
    0 < net realSaving basePacked actual := by
  unfold net at *
  omega

-- The empirical bound is not assumed to hold. Final choice uses actual prices.
def best (old : Nat) : List Nat → Nat
  | [] => old
  | x::xs => best (if x < old then x else old) xs

theorem retain (old : Nat) (xs : List Nat) : best old xs ≤ old := by
  induction xs generalizing old with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    rw [best]
    exact Nat.le_trans (ih _) (by split <;> omega)

end Screening

-- The guarded chooser retains its current score on a tie. In particular,
-- every nonpositive proposal leaves an incumbent with score zero in place.
namespace Screening

def improve (current : Int) : List Int → Int
  | [] => current
  | x::xs => improve (if current < x then x else current) xs

theorem stay (scores : List Int) (current : Int)
    (noGain : ∀ x ∈ scores, x ≤ current) : improve current scores = current := by
  induction scores with
  | nil => rfl
  | cons a xs ih =>
    have h := noGain a (by simp)
    rw [improve, if_neg (by omega)]
    exact ih (fun x hx => noGain x (by simp [hx]))

theorem nonnegative (current : Int) (xs : List Int) :
    current ≤ improve current xs := by
  induction xs generalizing current with
  | nil => exact Int.le_refl _
  | cons x xs ih =>
    rw [improve]
    exact Int.le_trans (by split <;> omega) (ih _)

end Screening

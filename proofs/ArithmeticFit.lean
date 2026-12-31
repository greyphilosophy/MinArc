import Std

/-! General mode 16. Integer observations are in fixed units. Analytic
    score monotonicity and the supporting-line and curvature inequalities
    are hypotheses when reasoning about losses. The measured native
    trajectory and arithmetic coder are outside this model. -/
namespace ArithmeticFit

-- Residual discovery. Walsh stages form the two signed inner products
-- at each new binary split without scoring two independent traces.
def signedSum (xs : List Int) := xs.sum
theorem butterfly (a b : List Int) :
    (signedSum a + signedSum b, signedSum a - signedSum b) =
    (signedSum (a ++ b), signedSum (a ++ b.map Int.neg)) := by
  have neg (xs : List Int) : (xs.map Int.neg).sum = -xs.sum := by
    induction xs with
    | nil => simp
    | cons x xs ih =>
      simp only [List.map_cons,List.sum_cons,ih]
      change -x + -xs.sum = -(x + xs.sum)
      omega
  have append (l r : List Int) : (l ++ r).sum = l.sum + r.sum := by
    induction l with
    | nil => simp
    | cons a l ih => simp [ih,Int.add_assoc]
  simp only [signedSum,append,neg]
  exact Prod.ext rfl (by omega)

theorem direction (residual feature : Int) :
    (residual * feature > 0) → (-residual) * feature < 0 := by
  rw [Int.neg_mul]
  omega

-- Exact enclosure of the sum of floor-rounded probabilities. The real
-- denominators can be cleared by any common positive scale.
theorem floors (xs : List Nat) (d : Nat) (hd : d > 0) :
    (xs.map (· / d)).sum * d ≤ xs.sum ∧
    xs.sum ≤ ((xs.map (· / d)).sum + xs.length) * d := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have hm := Nat.mod_lt x hd
    have he := Nat.mod_add_div x d
    rw [Nat.mul_comm d] at he
    simp only [List.map_cons,List.sum_cons,List.length_cons,Nat.add_mul,Nat.one_mul] at ih ⊢
    omega

-- Independent monotone score equations, including constrained optima.
-- If the sign cannot be resolved the original interval is kept.
def narrow (lo hi mid : Nat) (gl gu : Int) : Nat × Nat :=
  if gl ≥ 0 then (lo,mid) else if gu ≤ 0 then (mid,hi) else (lo,hi)

theorem bracket (lo hi mid opt : Nat) (gl g gu : Int)
    (inside : lo ≤ opt ∧ opt ≤ hi) (bounds : gl ≤ g ∧ g ≤ gu)
    (left : 0 ≤ g → opt ≤ mid) (right : g ≤ 0 → mid ≤ opt) :
    (narrow lo hi mid gl gu).1 ≤ opt ∧ opt ≤ (narrow lo hi mid gl gu).2 := by
  unfold narrow
  split
  · exact ⟨inside.1,left (by omega)⟩
  · split
    · exact ⟨right (by omega),inside.2⟩
    · exact inside

-- A supporting line bounds the best possible reduction for a cell.
-- The distance in log odds is bounded above by the multiplier distance
-- divided by the lower multiplier. The caller supplies scaled distances.
theorem tangentGap (loss optimum grad displacement lo hi radius : Int)
    (support : loss - optimum ≤ grad * displacement)
    (bounds : lo ≤ grad ∧ grad ≤ hi)
    (dist : -radius ≤ displacement ∧ displacement ≤ radius) :
    loss - optimum ≤ max (max 0 hi) (-lo) * radius := by
  have hr : 0 ≤ radius := by omega
  apply Int.le_trans support
  by_cases h : 0 ≤ displacement
  · exact Int.le_trans (Int.mul_le_mul_of_nonneg_right (by omega : grad ≤ max (max 0 hi) (-lo)) h)
      (Int.mul_le_mul_of_nonneg_left dist.2 (by omega))
  · rw [← Int.neg_mul_neg grad displacement]
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_right
      (by omega : -grad ≤ max (max 0 hi) (-lo)) (by omega))
      (Int.mul_le_mul_of_nonneg_left (by omega) (by omega))

-- Asymmetric distances give the actual endpoint expression used by the checker.
theorem endpointGap (loss optimum grad delta gl gu left right : Int)
    (support : loss - optimum ≤ grad * delta)
    (bounds : gl ≤ grad ∧ grad ≤ gu)
    (dist : -right ≤ delta ∧ delta ≤ left) :
    loss - optimum ≤ max 0 (max (gu * left) (-gl * right)) := by
  apply Int.le_trans support
  by_cases h : 0 ≤ delta
  · have h₁ := Int.mul_le_mul_of_nonneg_right bounds.2 h
    by_cases u : 0 ≤ gu
    · have := Int.mul_le_mul_of_nonneg_left dist.2 u
      omega
    · have := Int.mul_le_mul_of_nonneg_right (show gu ≤ 0 by omega) h
      rw [Int.zero_mul] at this
      omega
  · rw [← Int.neg_mul_neg grad delta]
    have h₁ := Int.mul_le_mul_of_nonneg_right (show -grad ≤ -gl by omega)
      (show 0 ≤ -delta by omega)
    by_cases u : 0 ≤ -gl
    · have := Int.mul_le_mul_of_nonneg_left (show -delta ≤ right by omega) u
      omega
    · have := Int.mul_le_mul_of_nonneg_right (show -gl ≤ 0 by omega)
        (show 0 ≤ -delta by omega)
      rw [Int.zero_mul] at this
      omega

-- Sensitivity through one adaptive step. Dual numbers implement the
-- product rule on eta * (label - probability). dp is the local derivative
-- of probability with respect to the state. At a saturated clip reset to 0.
structure Jet where
  value : Int
  slope : Int

def mul (a b : Jet) : Jet :=
  ⟨a.value*b.value,a.slope*b.value+a.value*b.slope⟩

def feedback (state : Jet) (rate error dp : Int) (clipped : Bool) :=
  if clipped then 0
  else state.slope + (mul ⟨rate,1⟩ ⟨error,-(dp*state.slope)⟩).slope

theorem chain (x : Jet) (rate error dp : Int) :
    feedback x rate error dp false = x.slope + error - rate*(dp*x.slope) ∧
    feedback x rate error dp true = 0 := by
  simp [feedback,mul,Int.mul_neg]
  <;> omega

-- Projection of the independent causal learner agrees across chunks.
theorem stateReplay {S E : Type} (step : S → E → S) (s : S) (a b : List E) :
    (a++b).foldl step s = b.foldl step (a.foldl step s) := List.foldl_append

-- Quantized weights. Convexity implies that a grid point outside the
-- outward-rounded bracket cannot beat the nearer bracket endpoint.
theorem grid (loss : Nat → Nat) (l r : Nat) (h : r ≤ l+1)
    (down : ∀ j, j ≤ l → loss l ≤ loss j)
    (up : ∀ j, r ≤ j → loss r ≤ loss j) (j : Nat) :
    min (loss l) (loss r) ≤ loss j := by
  by_cases hj : j ≤ l
  · exact Nat.le_trans (Nat.min_le_left _ _) (down j hj)
  · exact Nat.le_trans (Nat.min_le_right _ _) (up j (by omega))

-- In common units a positive curvature floor gives gainBits*H ≤ 2*g².
-- The sparse bitmap is already paid, so one retained entry costs 8 bits.
theorem sparsePrune (gain h g2 : Nat) (pos : h > 0)
    (curvature : gain*h ≤ 2*g2) (cut : g2 ≤ 4*h) : gain ≤ 8 := by
  by_cases bad : gain ≤ 8
  · exact bad
  have hh := Nat.mul_le_mul_right h (show 9 ≤ gain by omega)
  omega

def header (kept : Nat) := 18 + 32 + kept
theorem storage (kept : Nat) : header kept < 18+256 ↔ kept < 224 := by
  unfold header
  omega

-- Finite wire selection includes each actual model description.
def best (inc : Nat) (xs : List Nat) := xs.foldl min inc
theorem minimum (inc : Nat) (xs : List Nat) :
    best inc xs ≤ inc ∧ (∀ n ∈ xs, best inc xs ≤ n) ∧
    (best inc xs = inc ∨ best inc xs ∈ xs) := by
  induction xs generalizing inc with
  | nil => simp [best]
  | cons a xs ih =>
    obtain ⟨h,h',att⟩ := ih (min inc a)
    simp only [best,List.foldl_cons,List.mem_cons] at *
    refine ⟨by omega,?_,?_⟩
    · intro n hn
      rcases hn with rfl | hn
      · omega
      · exact h' n hn
    · rcases att with eq | mem
      · by_cases cmp : inc ≤ a
        · left; omega
        · right; left; omega
      · exact Or.inr (Or.inr mem)

-- Observed packet lengths in bytes. Fixed includes framing and the
-- cheapest numeric or image streams. Each fit adds header and payload.

def CalgaryFixed := 171 + best 102400 [44985, 42086] + best 513864 [20009, 27043, 54286, 30271]
def CalgaryOld : List Nat := [2525358, 561259, 561181, 560924, 560919, 560730, 561240, 561131, 561109, 560984, 561207, 561150, 561274, 561269]
def CalgaryFit : List Nat := [274+560580, 89+560621, 18+560638, 274+560606, 54+560634]
theorem Calgary_minimum :
    best (best 811415 [654357, 635248, 3141711])
      ((CalgaryOld ++ CalgaryFit).map (fun n => CalgaryFixed+n)) =
      622922 := by decide

def CanterburyFixed := 145 + best 514944 [20213, 27176, 54612, 30438]
def CanterburyOld : List Nat := [2295840, 309532, 309625, 309318, 309457, 309155, 309652, 309400, 309617, 309339, 309638, 309405, 309547, 309522]
def CanterburyFit : List Nat := [274+309013, 88+309046, 18+309094, 274+309052, 62+309079]
theorem Canterbury_minimum :
    best (best 440016 [362468, 336880, 2810873])
      ((CanterburyOld ++ CanterburyFit).map (fun n => CanterburyFixed+n)) =
      329470 := by decide

end ArithmeticFit

import GradientPrices

namespace ObjExpansion

/- A local model for two blocks with zero linear terms.
   The cross term may have either sign. All coefficients use one integer
   scale. A bound on the Taylor remainder must come from the caller. -/
def quadratic (a b c u v : Int) := a*u*u + b*v*v + 2*c*u*v

theorem axes (a b c t : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    0 ≤ quadratic a b c t 0 ∧ 0 ≤ quadratic a b c 0 t := by
  have sq : 0 ≤ t*t := by
    cases Int.le_total 0 t with
    | inl h => exact Int.mul_nonneg h h
    | inr h => exact Int.mul_nonneg_of_nonpos_of_nonpos h h
  simpa [quadratic, Int.mul_assoc] using And.intro (Int.mul_nonneg ha sq) (Int.mul_nonneg hb sq)

-- A constructive negative-curvature direction, without an eigensolver.
theorem escape (a b c : Int) (ha : 0 < a) (det : a*b < c*c) :
    quadratic a b c (-c) a < 0 := by
  have eq : quadratic a b c (-c) a = a*(a*b-c*c) := by
    unfold quadratic
    rw [show (2:Int) = 1+1 by decide]
    rw [Int.add_mul, Int.one_mul]
    simp only [Int.mul_add, Int.add_mul, Int.one_mul, Int.neg_mul, Int.mul_neg, Int.neg_neg,
      Int.mul_sub, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
    omega
  rw [eq]
  have h := Int.mul_lt_mul_of_pos_left det ha
  rw [Int.mul_sub]
  omega

theorem paidEscape (a b c fee remainder actual : Int)
    (bound : actual ≤ quadratic a b c (-c) a + remainder)
    (budget : fee + remainder < -quadratic a b c (-c) a) :
    actual + fee < 0 := by omega

/- Higher orders. A path is active exactly when every required block is
   active. A probe touching fewer blocks can miss the complete gain. -/
def active (need onBlocks : List Nat) : Bool :=
  need.all (fun i => onBlocks.contains i)

def pathCost (base gain : Int) (need onBlocks : List Nat) :=
  base - if active need onBlocks then gain else 0

theorem hidden (base gain : Int) (need onBlocks : List Nat)
    (missing : ∃ i ∈ need, i ∉ onBlocks) :
    pathCost base gain need onBlocks = base := by
  obtain ⟨i,hi,no⟩ := missing
  have off : active need onBlocks ≠ true := by
    intro h
    exact no (by simpa using (List.all_eq_true.mp h i hi))
  simp [pathCost, off]

theorem unlocked (base gain fee : Int) (need : List Nat) (pays : fee < gain) :
    pathCost base gain need need + fee < base := by
  have h : active need need = true := List.all_eq_true.mpr (by simp)
  simp only [pathCost, h, ↓reduceIte]
  omega

-- In this toy architecture all one- and two-block probes tie the baseline.
theorem triple :
    [[0],[1],[2],[0,1],[0,2],[1,2]].all (fun xs =>
      pathCost 100 9 [0,1,2] xs == 100) = true ∧
    pathCost 100 9 [0,1,2] [0,1,2] + 8 < 100 := by decide

/- Distinct required future prediction sequences need distinct complete
   decoder states when the continuation supplied to each is the same. -/
private theorem countStates {H : Type} (state : H → Nat)
    (xs : List H) (ids : List Nat) (nd : xs.Nodup)
    (range : ∀ x ∈ xs, state x ∈ ids)
    (sep : ∀ x ∈ xs, ∀ y ∈ xs, state x = state y → x = y) :
    xs.length ≤ ids.length := by
  induction xs generalizing ids with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨absent,unique⟩ := List.nodup_cons.mp nd
    have hx := range x (by simp)
    have rest : ∀ y ∈ xs, state y ∈ ids.erase (state x) := by
      intro y hy
      have ne : state y ≠ state x := by
        intro e
        have same := sep y (by simp [hy]) x (by simp) e
        exact absent (same ▸ hy)
      exact (List.mem_erase_of_ne ne).mpr (range y (by simp [hy]))
    have h := ih _ unique rest (fun u hu v hv => sep u (by simp [hu]) v (by simp [hv]))
    rw [List.length_erase_of_mem hx] at h
    have pos : 0 < ids.length := List.length_pos_of_mem hx
    simp only [List.length_cons]
    omega

theorem informationBound {H O : Type} (bits : Nat) (xs : List H)
    (state : H → Nat) (readout : Nat → O) (required : H → O)
    (nd : xs.Nodup) (size : ∀ x ∈ xs, state x < 2^bits)
    (correct : ∀ x ∈ xs, readout (state x) = required x)
    (distinct : ∀ x ∈ xs, ∀ y ∈ xs, required x = required y → x = y) :
    xs.length ≤ 2^bits := by
  have h := countStates state xs (List.range (2^bits)) nd
    (fun x hx => List.mem_range.mpr (size x hx)) (by
      intro x hx y hy eq
      apply distinct x hx y hy
      rw [← correct x hx, ← correct y hy, eq])
  simpa using h

/- Exact recurrent emulation needs both output and transition compatibility.
   A recurrent step may itself represent several shared substeps. -/
def run {S I O : Type} (next : S → I → S) (out : S → O) (s : S) :
    List I → List O
  | [] => [out s]
  | i::is => out s :: run next out (next s i) is

theorem emulate {S T I O : Type} (project : S → T)
    (large : S → I → S) (small : T → I → T) (a : S → O) (b : T → O)
    (outputs : ∀ s, b (project s) = a s)
    (updates : ∀ s i, small (project s) i = project (large s i))
    (s : S) (xs : List I) :
    run small b (project s) xs = run large a s xs := by
  induction xs generalizing s with
  | nil => simp [run, outputs]
  | cons i is ih => simp [run, outputs, updates, ih]

-- A uniform lower bound must cover all descendants, including joint moves.
theorem prune {A : Type} (family : A → Prop) (payload fee : A → Nat)
    (base floor minFee : Nat)
    (p : ∀ x, family x → floor ≤ payload x)
    (f : ∀ x, family x → minFee ≤ fee x)
    (stop : base ≤ floor + minFee) :
    ∀ x, family x → base ≤ payload x + fee x := by
  intro x hx
  have := p x hx
  have := f x hx
  omega

end ObjExpansion

namespace ObjExpansion

-- Even an exhaustive search of all two-dimensional coordinate planes
-- can miss a three-dimensional descent direction in a quadratic.
def coupled (x y z : Int) := (x-y)*(x-y) + z*z - (x+x+y+y)*z

theorem planes (u v : Int) :
    coupled u v 0 = (u-v)*(u-v) ∧
    coupled u 0 v = (u-v)*(u-v) ∧
    coupled 0 u v = (u-v)*(u-v) := by
  simp [coupled, Int.neg_mul_neg, Int.sub_mul, Int.mul_sub, Int.mul_add, Int.add_mul, Int.mul_comm]
  <;> omega

theorem noPlaneDescent (u v : Int) :
    0 ≤ coupled u v 0 ∧ 0 ≤ coupled u 0 v ∧ 0 ≤ coupled 0 u v := by
  obtain ⟨a,b,c⟩ := planes u v
  rw [a,b,c]
  have sq : 0 ≤ (u-v)*(u-v) := by
    cases Int.le_total 0 (u-v) with
    | inl h => exact Int.mul_nonneg h h
    | inr h => exact Int.mul_nonneg_of_nonpos_of_nonpos h h
  exact ⟨sq,sq,sq⟩

theorem diagonal : coupled 1 1 1 = -3 := by decide

-- Exact finite differences of re-fitted context families, not derivatives
-- through integer arithmetic coding. The common sign-only stream ties
-- the unmodified control. Ids are zero-based and bound by the Python audit.
open ObjGradient

set_option maxRecDepth 8192 in
theorem observed :
    [0,55,56,57,51,58,59].map (fun i => (measured[i]?).map Trial.main) =
      [some 493002,some 493002,some 492969,some 492975,some 492864,
       some 492942,some 492966] := by decide

structure Square where
  base : Int
  left : Int
  right : Int
  both : Int
  deriving DecidableEq

def interaction (q : Square) := q.both - q.left - q.right + q.base

def signContext : Square := ⟨493002,492969,492975,492864⟩
def wordContext : Square := ⟨492975,492942,492966,492864⟩

def fromRows (base left right both : Nat) : Square :=
  let atRow := fun i : Nat => ((measured[i]?).map Trial.main).getD 0
  ⟨atRow base, atRow left, atRow right, atRow both⟩

set_option maxRecDepth 8192 in
theorem linked :
    fromRows 55 56 57 51 = signContext ∧
    fromRows 57 58 59 51 = wordContext := by
  decide

theorem empiricalCross :
    interaction signContext = -78 ∧ interaction wordContext = -69 := by decide

-- Arbitrary per-configuration net fees relative to the same control.
theorem trap (l r j : Int) :
    (signContext.base ≤ signContext.left + l ∧
     signContext.base ≤ signContext.right + r ∧
     signContext.both + j < signContext.base) ↔
    (33 ≤ l ∧ 27 ≤ r ∧ j ≤ 137) := by
  simp only [signContext]
  omega

theorem sharedFee (fee : Int) :
    (signContext.base ≤ signContext.left + fee ∧
     signContext.base ≤ signContext.right + fee ∧
     signContext.both + fee < signContext.base) ↔
    (33 ≤ fee ∧ fee ≤ 137) := by
  rw [trap]
  omega

end ObjExpansion

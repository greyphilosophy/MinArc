import Std

namespace MinArc.CapacityForecast

-- 1. Integer likelihoods with a common denominator at each decision.
-- Multiplication turns an ideal log-loss improvement of c bits into a
-- factor 2^c. No floating logarithm or coder rounding is assumed.
def likelihood : List Nat → Nat
  | [] => 1
  | x::xs => x * likelihood xs

theorem extraExpert (k total extra : Nat) :
    total * (k+1) < (total+extra)*k ↔ total < extra*k := by
  rw [Nat.mul_add, Nat.add_mul, Nat.mul_one]
  omega

theorem marginal (old new : List Nat) (c : Nat) :
    2^c * likelihood old < likelihood new ↔
    ∃ surplus : Nat, likelihood new = 2^c * likelihood old + surplus + 1 := by
  constructor
  · intro h
    exact ⟨likelihood new - (2^c * likelihood old + 1), by omega⟩
  · rintro ⟨s,hs⟩
    omega

-- 2. For centered residuals, ordered cross terms plus the diagonal
-- give the squared sum. Sum over time for the covariance numerator.
def diagonal : List Int → Int
  | [] => 0
  | x::xs => x*x + diagonal xs

def cross : List Int → Int
  | [] => 0
  | x::xs => x*xs.sum + xs.sum*x + cross xs

theorem moments (xs : List Int) : xs.sum * xs.sum = diagonal xs + cross xs := by
  induction xs with
  | nil => decide
  | cons a xs ih =>
    simp only [List.sum_cons, diagonal, cross, Int.add_mul, Int.mul_add, ih]
    omega

-- Effective K is K*D/A, with D diagonal and A aggregate energy.
theorem effectiveBound (k d a : Nat) (nonnegCross : d ≤ a) :
    k*d ≤ k*a := Nat.mul_le_mul_left _ nonnegCross

-- 3. Identical experts leave the average unchanged. A residual range
-- of at most delta bounds the one-step change in the unrounded mean.
theorem duplicate (p k : Nat) : k*p + p = (k+1)*p := by simp [Nat.add_mul]

theorem boundedShift (k total q delta : Nat) (h : k*q ≤ total + delta) :
    (total+q)*k ≤ total*(k+1)+delta := by
  rw [Nat.add_mul,Nat.mul_add,Nat.mul_one,Nat.mul_comm q]
  omega

-- 4. If the previous output update reduces the true-bit probability
-- on the next visit, it hurts that frozen-state prediction.
theorem interference (p q rest : Nat) (pos : 0 < rest) :
    q*rest < p*rest ↔ q < p := Nat.mul_lt_mul_right pos

-- 5. Disjoint specializations with a minimum amount of evidence.
theorem support (visits : List Nat) (m : Nat) (h : ∀ v ∈ visits, m ≤ v) :
    visits.length*m ≤ visits.sum := by
  induction visits with
  | nil => simp
  | cons v vs ih =>
    have hv := h v (by simp)
    have hs := ih (fun z hz => h z (by simp [hz]))
    simp only [List.length_cons,List.sum_cons,Nat.add_mul,Nat.one_mul]
    omega

-- 6. Joint selection over explicitly measured (active,width) cells.
structure Cell where
  active : Nat
  width : Nat
  bytes : Nat
  deriving DecidableEq

def best (a b : Cell) := if a.bytes ≤ b.bytes then a else b

theorem joint (a : Cell) (xs : List Cell) :
    let c := xs.foldl best a
    c ∈ a::xs ∧ ∀ x ∈ a::xs, c.bytes ≤ x.bytes := by
  induction xs generalizing a with
  | nil => simp
  | cons b xs ih =>
    have h := ih (best a b)
    simp only [List.foldl_cons,List.mem_cons] at *
    unfold best at *
    by_cases hab : a.bytes ≤ b.bytes
    · simp only [if_pos hab] at h ⊢
      refine ⟨?_, ?_⟩
      · rcases h.1 with e | e
        · exact Or.inl e
        · exact Or.inr (Or.inr e)
      · intro x hx
        rcases hx with rfl | rfl | hx
        · exact h.2 _ (Or.inl rfl)
        · exact Nat.le_trans (h.2 _ (Or.inl rfl)) (by assumption)
        · exact h.2 _ (Or.inr hx)
    · simp only [if_neg hab] at h ⊢
      refine ⟨Or.inr h.1, ?_⟩
      intro x hx
      rcases hx with rfl | hx
      · exact Nat.le_trans (h.2 _ (Or.inl rfl)) (by omega)
      · exact h.2 _ hx

-- 7. A certified future floor can stop search. An extrapolation alone cannot.
theorem stop (inc floor : Nat) (unseen : List Cell)
    (bound : ∀ x ∈ unseen, floor ≤ x.bytes) (h : inc ≤ floor) :
    ∀ x ∈ unseen, inc ≤ x.bytes := fun x hx => Nat.le_trans h (bound x hx)

-- Prefixes here must be irrevocably emitted bytes of the same run.
theorem emittedStop (inc emitted reader tail actualReader : Nat)
    (hr : reader ≤ actualReader) (h : inc ≤ emitted + 4 + reader) :
    inc ≤ emitted + tail + 4 + actualReader := by omega

-- Six times the two holdouts, from the curve D(k)=a+b/k.
def predict6 (x y : Int) := (8*y-2*x, 9*y-3*x)

theorem inverseFit (a b x y : Int) (hx : 16*x = 16*a+b) (hy : 32*y = 32*a+b) :
    let p := predict6 x y
    48*p.1 = 6*(48*a+b) ∧ 64*p.2 = 6*(64*a+b) := by
  simp only [predict6]
  omega

end MinArc.CapacityForecast

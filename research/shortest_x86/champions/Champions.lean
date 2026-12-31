import Init

namespace Champions

-- Decisions are emitted before updating with the next bit.
def forecasts {S : Type} (predict : S → Nat) (learn : S → Bool → S) :
    S → List Bool → List Nat
  | _, [] => []
  | state, bit :: rest => predict state :: forecasts predict learn (learn state bit) rest

theorem noLookahead {S : Type} (p : S → Nat) (u : S → Bool → S)
    (state : S) (past future : List Bool) :
    (forecasts p u state (past ++ future)).take past.length =
    forecasts p u state past := by
  induction past generalizing state with
  | nil => simp [forecasts]
  | cons a tail ih => simp [forecasts, ih]

-- Candidate strings that continue a prefix partition into two disjoint groups.
def votes (b : Bool) (xs : List (Bool × Nat)) :=
  (xs.map (fun x => if x.1 = b then x.2 else 0)).sum

theorem wordMass (xs : List (Bool × Nat)) :
    votes false xs + votes true xs = (xs.map Prod.snd).sum := by
  induction xs with
  | nil => rfl
  | cons a tail ih =>
    rcases a with ⟨b,w⟩
    cases b <;> simp [votes] at * <;> omega

-- Forgetting and the ridge penalty retain positive coordinate denominators.
theorem ridgePositive (energy penalty : Nat) (h : 0 < penalty) :
    0 < energy + penalty := by omega

-- With all other coefficients fixed, a regularised least-squares sweep solves
-- A*x=B. The exact scaled excess objective for displacement d is A*d*d.
def objective (a b x : Int) := a*x*x - b*x - b*x

theorem coordinateStep (a b x d : Int) (fit : a*x = b) :
    objective a b (x+d) = objective a b x + a*d*d := by
  subst b
  unfold objective
  simp only [Int.mul_add, Int.add_mul, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
  omega

theorem coordinateOptimal (a b x d : Int) (fit : a*x = b) (ha : 0 < a) :
    objective a b x ≤ objective a b (x+d) := by
  rw [coordinateStep a b x d fit, Int.mul_assoc a d d]
  have sq : 0 ≤ d*d := by
    by_cases hd : 0 ≤ d
    · exact Int.mul_nonneg hd hd
    · have hh : 0 ≤ -d := by omega
      simpa only [Int.neg_mul, Int.mul_neg, Int.neg_neg] using Int.mul_nonneg hh hh
  have h := Int.mul_nonneg (Int.le_of_lt ha) sq
  omega

-- Before normalisation, posterior masses are likelihood times prior mass.
-- A uniform restart with numerator 1/32 on each side reserves both experts.
def restart (x y : Nat) := 30*x+(x+y)
theorem posterior (p q a b : Nat) (h : 0 < p*a+q*b) :
    0 < restart (p*a) (q*b) ∧
    restart (p*a) (q*b) + restart (q*b) (p*a) = 32*(p*a+q*b) := by
  unfold restart
  omega

theorem blendStrict (l₁ r₁ l₂ r₂ : Nat) (h₁ : l₁ < r₁) (h₂ : l₂ < r₂) :
    (127*l₁+l₂)/128 < (127*r₁+r₂)/128 := by omega

-- Squared Euclidean distance over eight signed coordinates in [-63,63].
theorem retrievalBound (ds : List Nat) (h : ∀ d ∈ ds, d ≤ 15876) :
    ds.sum ≤ ds.length * 15876 := by
  induction ds with
  | nil => simp
  | cons a tail ih =>
    have ha := h a (by simp)
    have ht := ih (fun d hd => h d (by simp [hd]))
    simp only [List.sum_cons,List.length_cons]
    omega

theorem pageStorage (i : Nat) (h : i < 513216*8) :
    i+1 < 4105729 ∧ i/8 < 513216 := by omega

theorem hiddenIndex (j k : Nat) (hj : j < 128) (hk : k < 8) :
    8*j+k < 1024 := by omega

-- Use signed differences since individual components may regress.
theorem gap (ours theirs ourData theirData : Int) :
    ours-theirs = (ourData-theirData) +
      ((ours-ourData)-(theirs-theirData)) := by omega

end Champions

namespace Champions

-- The exact common-denominator EMA comparison, before roundoff.
def drift (fast slow loss : Nat) :=
  20 * (16 * (31 * fast + loss)) > 20 * (511 * slow + loss) + 37 * 512

theorem levelLoss (x : Nat) : ¬ drift x x x := by
  unfold drift
  omega

theorem cooldown (since : Nat) (eligible : 4096 ≤ since) :
    4097 ≤ since + 1 := by omega

-- Moving a breakpoint leaves both the record length and header offsets fixed.
theorem shiftSpan (a b d : Nat) (ok : d ≤ b) :
    (a + d) + (b - d) = a + b := by omega

-- Saturating the two counters before a surprise keeps byte storage bounded.
def bump (x : Nat) := min 255 (x+1)
def discount (x : Nat) := if x > 5 then 3 + x/2 else x

theorem countsBound (x : Nat) (hx : x ≤ 255) :
    bump x ≤ 255 ∧ discount x ≤ 255 := by
  unfold bump discount
  split <;> omega

-- Public archive accounting for the PR 99 reference, in bytes.
example : 9256 + 502 = 571239 - 561481 := by decide
example : 37862 + 4273 = 571239 - 529104 := by decide
example : 58060 + 1270 = 571239 - 511909 := by decide
example : drift 5 2 10 := by unfold drift; decide
example : ¬ drift 2 2 1 := by unfold drift; decide
example : restart 1 3 + restart 3 1 = 128 := by decide

end Champions

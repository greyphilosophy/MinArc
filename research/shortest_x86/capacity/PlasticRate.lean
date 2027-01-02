import Std

namespace MinArc.PlasticRate

-- 1. Signed fixed-grid gradient coordinates, past update and new target.
def alignment (pairs : List (Int × Int)) :=
  (pairs.map (fun p => p.1 * p.2)).sum

theorem gradientEnergy (pairs : List (Int × Int)) :
    (pairs.map (fun p => (p.1-p.2)*(p.1-p.2))).sum =
    (pairs.map (fun p => p.1*p.1+p.2*p.2)).sum - 2 * alignment pairs := by
  unfold alignment
  induction pairs with
  | nil => decide
  | cons p xs ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [ih]
    simp only [Int.sub_mul, Int.mul_sub,
      Int.mul_add, Int.mul_comm p.2 p.1]
    omega

-- 2. Three observed losses encode exact first and second differences.
-- These are discrete derivatives, not smoothness assumptions.
structure Scores where
  stop : Int
  normal : Int
  double : Int
  deriving DecidableEq

def slope (s : Scores) := s.double - s.stop
def curve (s : Scores) := s.double + s.stop - 2*s.normal

theorem secants (s : Scores) :
    slope s - curve s = 2*(s.normal-s.stop) ∧
    slope s + curve s = 2*(s.double-s.normal) := by
  unfold slope curve
  omega

-- 3. Strict improvement in either direction, flat or locally optimal.
theorem localMinimum (s : Scores) :
    (s.normal ≤ s.stop ∧ s.normal ≤ s.double) ↔
      (-curve s ≤ slope s ∧ slope s ≤ curve s) := by
  unfold slope curve
  omega

theorem direction (s : Scores) :
    (s.stop < s.normal ↔ slope s > curve s) ∧
    (s.double < s.normal ↔ slope s < -curve s) ∧
    (s.stop = s.normal ∧ s.double = s.normal ↔ slope s = 0 ∧ curve s = 0) := by
  unfold slope curve
  omega

-- 4. A correction to one vote changes the residual sum by that amount.
-- The other votes can reverse the preference of an individual expert.
def sq (x : Int) := x*x

theorem preferences (own others delta : Int) :
    sq (own+others+delta)-sq (own+others) =
      sq (own+delta)-sq own + 2*(others*delta) := by
  simp only [sq, Int.add_mul, Int.mul_add, Int.mul_comm delta others]
  omega

theorem conflict :
    sq (1-1) < sq 1 ∧ sq (1-3-1) > sq (1-3) := by decide

-- 5. Strict comparisons implement the tie priority normal, double, stop.
inductive Rate | pause | normal | double deriving DecidableEq

def score (s : Scores) : Rate → Int
  | .pause => s.stop
  | .normal => s.normal
  | .double => s.double

def choose (s : Scores) (allow : Bool) :=
  let r : Rate := if s.double < s.normal then .double else .normal
  if allow && decide (s.stop < score s r) then Rate.pause else r

theorem optimal (s : Scores) (allow : Bool) (r : Rate)
    (ok : r ≠ .pause ∨ allow = true) :
    score s (choose s allow) ≤ score s r := by
  by_cases d : s.double < s.normal
  · by_cases h : s.stop < s.double <;> cases allow <;> cases r <;>
      simp [choose,score,d,h] at ok ⊢ <;> omega
  · by_cases h : s.stop < s.normal <;> cases allow <;> cases r <;>
      simp [choose,score,d,h] at ok ⊢ <;> omega

theorem stops (s : Scores) :
    choose s true = .pause ↔ s.stop < s.normal ∧ s.stop < s.double := by
  by_cases h : s.double < s.normal <;> simp [choose,h,score] <;> omega

theorem restart (s : Scores) (h : s.normal ≤ s.stop ∨ s.double ≤ s.stop) :
    choose s true ≠ .pause := by rw [ne_eq,stops]; omega

-- 6. Select on the completed block. If all scores change by at most d
-- between blocks, the next block regret is at most 2d on that same trace.
theorem tracking (past future : Scores) (d : Int)
    (drift : ∀ r, -d ≤ score future r - score past r ∧
                      score future r - score past r ≤ d) (oracle : Rate) :
    score future (choose past true) ≤ score future oracle + 2*d := by
  have h := optimal past true oracle (Or.inr rfl)
  have a := drift (choose past true)
  have b := drift oracle
  omega

-- If only the completed blocks are available, the state used to score
-- the incoming block is independent of its targets and of all later blocks.
def causal : Rate → List Scores → List Rate
  | _, [] => []
  | r, s::ss => r :: causal (choose s true) ss

theorem causalPrefix (r : Rate) (past future : List Scores) :
    (causal r (past ++ future)).take past.length = causal r past := by
  induction past generalizing r with
  | nil => simp [causal]
  | cons s ss ih => simp [causal,ih]

theorem pauseThenRestart (r : Rate) (a b : Scores)
    (bad : a.stop < a.normal ∧ a.stop < a.double)
    (good : b.normal ≤ b.stop ∨ b.double ≤ b.stop) :
    (causal r [a,b,b])[1]? = some .pause ∧
    (causal r [a,b,b])[2]? ≠ some .pause := by
  simp [causal,(stops a).mpr bad,restart b good]

-- 7. A bound on movement of the predictor's probability bounds the
-- possible drop in squared loss. This applies to a fixed observation.
theorem remaining (e z limit : Int) (bound : 2*(e*z) ≤ limit) :
    sq e - sq (e-z) ≤ limit := by
  have h : 0 ≤ z*z := by
    by_cases hz : 0 ≤ z
    · exact Int.mul_nonneg hz hz
    · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
  simp only [sq,Int.sub_mul,Int.mul_sub,Int.mul_comm z e]
  omega

-- Exact upper bound on the savings from either alternative at the
-- center of this finite grid, in twice-score units. Zero covers staying.
theorem gridBound (s : Scores) (r : Rate) :
    2*(s.normal-score s r) ≤ max 0 (max (slope s-curve s) (-slope s-curve s)) := by
  cases r <;> simp only [score,slope,curve] <;> omega

-- If an established floor for all omitted policies already loses, the
-- fixed-grid incumbent cannot be improved by one of them.
theorem safeStop (best floor : Nat) (unseen : List Nat)
    (cert : ∀ n ∈ unseen, floor ≤ n) (done : best ≤ floor) :
    ∀ n ∈ unseen, best ≤ n := fun n hn => Nat.le_trans done (cert n hn)

theorem breakEven (reader stream oldReader oldStream : Int) :
    reader + stream < oldReader + oldStream ↔
    reader-oldReader < oldStream-stream := by omega

def grid : List (List Nat) := [[0,0,0,47]] ++
  [1,2].flatMap fun mode => [256,2048].flatMap fun period =>
    [0,1].map fun floor => [mode,period,floor,47]

theorem cardinality : grid.length = 9 ∧ grid.Nodup := by decide

-- Reuse the first score slot for the reduced step. Units are quarters.
namespace Fractional
def quarters (k : Nat) : Rate → Nat
  | .pause => k
  | .normal => 4
  | .double => 8

theorem positive (k : Nat) (hk : 1 ≤ k ∧ k ≤ 3) (r : Rate) :
    1 ≤ quarters k r ∧ quarters k r ≤ 8 := by
  cases r <;> simp [quarters] <;> omega

theorem reduced (k : Nat) (hk : k < 4) (s : Scores) :
    quarters k (choose s true) < 4 ↔ s.stop < s.normal ∧ s.stop < s.double := by
  rw [← stops]
  cases choose s true <;> simp [quarters,hk]

-- Replacing the previous step, in quarter units, at fixed hidden state.
theorem replaceStep (base direction applied candidate : Int) :
    (4*base + applied*direction) + (candidate-applied)*direction =
      4*base + candidate*direction := by
  rw [Int.sub_mul]
  omega

-- At a fixed residual e, a measured change z in the predicted probability
-- helps precisely when its signed alignment pays for the squared change.
theorem helps (e z : Int) : sq (e-z) < sq e ↔ z*z < 2*(e*z) := by
  simp only [sq,Int.sub_mul,Int.mul_sub,Int.mul_comm z e]
  omega

-- Compare secants with unequal denominators by positive cross products.
def bend (k : Int) (s : Scores) :=
  (4-k)*(s.double-s.normal) - 4*(s.normal-s.stop)

theorem convexSecants (k : Int) (s : Scores) :
    0 ≤ bend k s ↔ 4*(s.normal-s.stop) ≤ (4-k)*(s.double-s.normal) := by
  unfold bend
  omega

theorem noWorseOnBlock (s : Scores) :
    score s (choose s true) ≤ score s (choose s false) :=
  optimal s true _ (Or.inr rfl)

def plans := [[3,256,1,47],[3,256,2,47],[3,256,3,47],[3,2048,2,47]]
theorem coverage : (grid ++ plans).length = 13 ∧ (grid ++ plans).Nodup := by decide
end Fractional
end MinArc.PlasticRate

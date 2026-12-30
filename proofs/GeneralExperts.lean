import Std

/-! Integer safety, prefix causality, teacher synchronization and the
    complete wire price for OCX1. Native arithmetic coding is tested separately. -/
namespace GeneralExperts

def clipped (x : Int) := max (-4096) (min 4096 x)

theorem table_index (x : Int) :
    0 ≤ 4096 + clipped x ∧ 4096 + clipped x ≤ 8192 := by
  unfold clipped
  omega

def backoff (prev next : Int) :=
  if next = 0 then prev else (prev + 3*next).tdiv 4

theorem backoff_range (a b : Int)
    (ha : -160 ≤ a ∧ a ≤ 160) (hb : -160 ≤ b ∧ b ≤ 160) :
    -160 ≤ backoff a b ∧ backoff a b ≤ 160 := by
  unfold backoff
  split
  · exact ha
  · have t : -640 ≤ a + 3*b ∧ a + 3*b ≤ 640 := by omega
    generalize a + 3*b = x at *
    cases x with
    | ofNat k =>
      change -640 ≤ (k : Int) ∧ (k : Int) ≤ 640 at t
      simp [Int.tdiv]
      omega
    | negSucc k =>
      simp [Int.tdiv]
      omega

-- All four spatial taps come from the completed prefix.
theorem past_only (i stride : Nat) (hs : 3 ≤ stride) (hi : 2*stride + 1 ≤ i) :
    i-stride < i ∧ i-stride-1 < i ∧ i+1-stride < i ∧ i-2*stride < i := by omega

theorem gate_index (confidence matchFlag ready top : Nat)
    (hc : confidence ≤ 16) (hm : matchFlag ≤ 1)
    (hr : ready ≤ 1) (ht : top ≤ 7) :
    1032 + confidence + 17*(matchFlag+2*ready+4*top) < 2048 := by omega

-- Each of the five 16-feature rows has bounded products. The same bound
-- covers partial sums, including a negative correction.
def dotBound : Int := 80 * 16384 * 320
theorem dot_safe : dotBound + 4096 < 2147483647 := by decide

variable {S E : Type}
def train (step : S → Bool → S) (adjust : E → S → Bool → E)
    (state : S × E) (bit : Bool) :=
  (step state.1 bit, adjust state.2 state.1 bit)

theorem teacher_independent (step : S → Bool → S) (adjust : E → S → Bool → E)
    (bits : List Bool) (s : S) (e : E) :
    (bits.foldl (train step adjust) (s,e)).1 = bits.foldl step s := by
  induction bits generalizing s e with
  | nil => rfl
  | cons b bs ih => exact ih _ _

structure Offers where
  prior : Nat
  trial : Option Nat

def choose (o : Offers) := min o.prior (o.trial.getD o.prior)
def archive (price : Offers → Nat) (xs : List Offers) :=
  48 + 40*xs.length + (xs.map price).sum

theorem no_regression (xs : List Offers) :
    archive choose xs ≤ archive Offers.prior xs := by
  unfold archive
  apply Nat.add_le_add_left
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (Nat.min_le_left _ _) ih

theorem installed_gain (xs : List Offers) (extra : Nat) :
    archive choose xs + extra < archive Offers.prior xs ↔
    extra < archive Offers.prior xs - archive choose xs := by omega
end GeneralExperts

namespace GeneralExperts

-- The residual is bounded independently of the original predictor logit.
theorem residual_index (teacher residual : Int) :
    0 ≤ 4096 + clipped (clipped teacher + residual) ∧
    4096 + clipped (clipped teacher + residual) ≤ 8192 := table_index _

-- The arithmetic state may be different at each step. The alphabet and
-- probability are determined by the common causal state. This theorem
-- assumes the bit codec can read each encoded bit with its own forecast.
variable {S P : Type}
def decisions (predict : S → P) (step : S → Bool → S) :
    S → List Bool → List (P × Bool)
  | _, [] => []
  | s, b::tail => (predict s,b) :: decisions predict step (step s b) tail

def replay [DecidableEq P] (predict : S → P) (step : S → Bool → S) :
    S → List (P × Bool) → Option (List Bool)
  | _, [] => some []
  | s, (q,b)::tail =>
    if q = predict s then (replay predict step (step s b) tail).map (b :: ·)
    else none

theorem lockstep [DecidableEq P] (predict : S → P) (step : S → Bool → S)
    (s : S) (bits : List Bool) :
    replay predict step s (decisions predict step s bits) = some bits := by
  induction bits generalizing s with
  | nil => rfl
  | cons b bs ih => simp [decisions, replay, ih]

-- The member prices include 12 bytes of native metadata and all termination
-- bytes. These are measurements, not a formal evaluation of the compressor.
theorem measured :
    archive choose [⟨654269, some 635160⟩] = 635248 ∧
    archive choose [⟨362380, some 336792⟩] = 336880 ∧
    635248 + 17592 < 654357 ∧ 336880 + 17592 < 362468 := by decide

end GeneralExperts

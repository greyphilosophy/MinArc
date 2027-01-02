import Std

namespace MinArc.Spectral.Persistence

structure Pair where
  re : Int
  im : Int

def power (p : Pair) := p.re*p.re+p.im*p.im
def dot (a b : Pair) := a.re*b.re+a.im*b.im
def difference (a b : Pair) : Pair := ⟨a.re-b.re,a.im-b.im⟩

-- Predict the next quadrature vector using the last one. Persistence must
-- pay for the magnitude being carried forward, even at identical frequency.
theorem carry (next prior : Pair) :
    power (difference next prior) < power next ↔ 2*dot next prior > power prior := by
  simp only [power,difference,dot,Int.sub_mul,Int.mul_sub]
  rw [Int.mul_comm prior.re next.re, Int.mul_comm prior.im next.im]
  omega

theorem samePowerWrongPhase :
    let a : Pair := ⟨9,0⟩
    let b : Pair := ⟨-9,0⟩
    power a = power b ∧ power (difference b a) > power b := by decide

-- Remove the frame mean without division. Adding a constant to every
-- residual changes neither centered component.
def centered (n response signalSum waveSum : Int) :=
  n*response - signalSum*waveSum

theorem dcInvariant (n r s w c : Int) :
    centered n (r+c*w) (s+n*c) w = centered n r s w := by
  simp only [centered,Int.mul_add,Int.add_mul,Int.mul_assoc]
  omega

theorem separated (i lag width : Nat) (h : 1 ≤ lag) :
    i*width+width ≤ (i+lag)*width := by
  rw [Nat.add_mul]
  have m := Nat.mul_le_mul_right width h
  omega

-- Incoming evidence is indexed by completed frame, with a zero initial
-- score. This numerator has implicit denominator 16^(n-1) at n>0.
def evidence (gain : Nat → Int) : Nat → Int
  | 0 => 0
  | n+1 => 15 * evidence gain n + 16^n * gain n

theorem noLookahead (a b : Nat → Int) (n : Nat) (h : ∀ j < n, a j = b j) :
    evidence a n = evidence b n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [evidence,evidence,ih (fun j hj => h j (by omega)),h n (by omega)]

theorem onset (a : Nat → Int) (n : Nat) :
    evidence a (n+1) > 0 ↔ 16^n * a n > -(15 * evidence a n) := by
  rw [evidence]
  omega

-- For equal mass denominators, comparing products compares sequence
-- likelihoods exactly. A B-bit description needs a factor strictly above 2^B.
abbrev Observation := Nat × Nat
def mass (pick : Observation → Nat) : List Observation → Nat
  | [] => 1
  | x :: xs => pick x * mass pick xs

theorem massAppend (pick : Observation → Nat) (xs ys : List Observation) :
    mass pick (xs ++ ys) = mass pick xs * mass pick ys := by
  induction xs with
  | nil => simp [mass]
  | cons x xs ih => simp [mass,ih,Nat.mul_assoc]

def pays (xs : List Observation) (bits : Nat) :=
  mass Prod.fst xs > 2^bits * mass Prod.snd xs

theorem concatenate (xs ys : List Observation) (a b : Nat)
    (x : pays xs a) (y : pays ys b) : pays (xs ++ ys) (a+b) := by
  have h := Nat.mul_lt_mul_of_lt_of_lt x y
  unfold pays
  rw [massAppend,massAppend,Nat.pow_add]
  rw [Nat.mul_mul_mul_comm] at h
  exact h

theorem directionIsInsufficient :
    let xs : List Observation := [(51,50),(51,50),(1,50)]
    mass Prod.fst xs < mass Prod.snd xs := by decide

theorem costThreshold (baseline stream reader descriptor : Nat) :
    stream + reader + descriptor < baseline ↔
    reader + descriptor < baseline - stream := by omega

end MinArc.Spectral.Persistence

namespace MinArc.Spectral.Persistence

def opposite (p : Pair) : Pair := ⟨-p.re,-p.im⟩

theorem invertInsteadOfKeep (next prior : Pair) :
    power (difference next (opposite prior)) < power (difference next prior) ↔
      dot next prior < 0 := by
  simp only [difference,opposite,power,dot,Int.sub_mul,Int.mul_sub,Int.neg_mul,Int.mul_neg]
  rw [Int.mul_comm prior.re next.re,Int.mul_comm prior.im next.im]
  omega

theorem invertInsteadOfSilence (next prior : Pair) :
    power (difference next (opposite prior)) < power next ↔
      -2*dot next prior > power prior := by
  rw [carry]
  simp only [dot,opposite,power,Int.mul_neg,Int.neg_mul]
  omega

-- A negative dot product can favor inversion over keeping while still
-- failing to justify the amplitude of the inverted correction.
theorem weakReversal :
    let a : Pair := ⟨8,0⟩
    let b : Pair := ⟨-1,0⟩
    dot b a < 0 ∧ power b < power (difference b (opposite a)) := by decide

def centeredReLU (bias x : Int) := max 0 (bias+x) - max 0 bias

theorem distinctActions :
    centeredReLU 0 (-8) ≠ -centeredReLU 0 8 := by decide

-- The decision at frame n uses only the two completed vectors before n.
def reverseAt (history : Nat → Pair) (n : Nat) : Bool :=
  decide (2 ≤ n ∧ dot (history (n-1)) (history (n-2)) < 0)

theorem reverseCausal (x y : Nat → Pair) (n : Nat) (h : ∀ j < n, x j = y j) :
    reverseAt x n = reverseAt y n := by
  unfold reverseAt
  by_cases ready : 2 ≤ n
  · rw [h (n-1) (by omega),h (n-2) (by omega)]
  · simp [ready]

end MinArc.Spectral.Persistence

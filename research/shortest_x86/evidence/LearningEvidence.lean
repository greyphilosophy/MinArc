import Std

/-!
# Learning evidence for MinArc's regional mixer

At a causal alarm, clone the state and run two policies on the SAME
subsequent bits. Each makes its forecast before observing the bit. History
is stored newest first. D is a common positive probability denominator.
All arithmetic here is exact. No real-log approximation or packet rounding.
-/
namespace MinArc.LearningEvidence

abbrev History := List Bool

structure Policy (D : Nat) where
  one : History → Nat
  valid : ∀ h, one h ≤ D

variable {D : Nat}

def weight (p : Policy D) (h : History) (b : Bool) :=
  if b then p.one h else D - p.one h

theorem normalized (p : Policy D) (h : History) :
    weight p h false + weight p h true = D := by
  simpa [weight] using Nat.sub_add_cancel (p.valid h)

-- a and b have the same omitted denominator. At depth n it is D^n.
structure Mass where
  a : Nat
  b : Nat
  deriving DecidableEq, Repr

def start : Mass := ⟨1,1⟩

def push (p q : Policy D) (h : History) (m : Mass) (y : Bool) : Mass :=
  ⟨m.a * weight p h y, m.b * weight q h y⟩

def follow (p q : Policy D) (h : History) (m : Mass) : List Bool → Mass
  | [] => m
  | y::ys => follow p q (y::h) (push p q h m y) ys

theorem splitTrace (p q : Policy D) (h : History) (m : Mass) (xs ys : List Bool) :
    follow p q h m (xs ++ ys) =
    follow p q (xs.reverse ++ h) (follow p q h m xs) ys := by
  induction xs generalizing h m with
  | nil => simp [follow]
  | cons y xs ih => simp [follow,ih,List.append_assoc]

-- A likelihood mixture has child probability
-- total(child) / (D * total(parent)), when the denominator is positive.
def total (m : Mass) := m.a + m.b

theorem mixtureNormalized (p q : Policy D) (h : History) (m : Mass) :
    total (push p q h m false) + total (push p q h m true) = total m * D := by
  simp only [total,push,Nat.add_mul]
  have hp := congrArg (m.a * ·) (normalized p h)
  have hq := congrArg (m.b * ·) (normalized q h)
  simp only [Nat.mul_add] at hp hq
  omega

-- Relative to either pure policy the equal mixture pays at most one
-- ideal bit ONCE for the entire interval. Its denominator is doubled.
theorem oneBit (m : Mass) : max m.a m.b ≤ total m := by
  unfold total
  omega

-- Strict improvement after k bits of additional description cost.
theorem pays (m : Mass) (k : Nat) :
    2 * (2^k * m.a) < total m ↔ (2 * 2^k - 1) * m.a < m.b := by
  have pos : 1 ≤ 2^k := Nat.pow_pos (by decide)
  rw [← Nat.mul_assoc, Nat.sub_mul, Nat.one_mul]
  have h := Nat.mul_le_mul_right m.a (show 1 ≤ 2 * 2^k by omega)
  simp only [Nat.one_mul] at h
  unfold total
  omega

-- Count the baseline probability mass of paths crossing the likelihood
-- threshold at ANY prefix through horizon n, scaled to the final denominator.
-- Once a crossing occurs, count the whole subtree exactly once.
def crossing (p q : Policy D) (t : Nat) (h : History) (m : Mass) : Nat → Nat
  | 0 => if t*m.a ≤ m.b then m.a else 0
  | n+1 =>
    if t*m.a ≤ m.b then m.a * D^(n+1)
    else crossing p q t (false::h) (push p q h m false) n +
         crossing p q t (true::h) (push p q h m true) n

theorem budget (p q : Policy D) (t : Nat) (h : History) (m : Mass) (n : Nat) :
    t * crossing p q t h m n ≤ m.b * D^n := by
  induction n generalizing h m with
  | zero =>
    rw [crossing]
    split <;> simp_all
  | succ n ih =>
    rw [crossing]
    split
    · rename_i ht
      rw [← Nat.mul_assoc]
      exact Nat.mul_le_mul_right _ ht
    · rw [Nat.mul_add]
      have h1 := ih (false::h) (push p q h m false)
      have h2 := ih (true::h) (push p q h m true)
      apply Nat.le_trans (Nat.add_le_add h1 h2)
      simp only [push]
      rw [← Nat.add_mul, ← Nat.mul_add, normalized, Nat.mul_assoc, Nat.pow_succ']
      exact Nat.le_refl _

-- Under the baseline conditional law, the crossing probability is at most
-- 1/t for any finite horizon. There is no repeated-look penalty here.
theorem anytime (p q : Policy D) (t n : Nat) (h : History) :
    t * crossing p q t h start n ≤ D^n := by
  simpa [start] using budget p q t h start n

-- Pay for all alternatives, including any separately restarted trials.
-- The sum of alarm masses bounds the union even when alarms overlap.
theorem family (p : Policy D) (qs : List (Policy D)) (t n : Nat) (h : History) :
    t * (qs.map (fun q => crossing p q t h start n)).sum ≤ qs.length * D^n := by
  induction qs with
  | nil => simp
  | cons q qs ih =>
    simp only [List.map_cons,List.sum_cons,List.length_cons,Nat.mul_add,Nat.succ_mul]
    rw [Nat.add_comm (qs.length * D^n)]
    exact Nat.add_le_add (anytime p q t n h) ih

-- The same observations can favor opposite choices on the continuation.
def fair : Policy 4 := ⟨fun _ => 2, by intro; simp⟩
def tilted : Policy 4 := ⟨fun _ => 3, by intro; simp⟩
def seen := List.replicate 7 true
def common := follow fair tilted [] start seen

theorem alarmExample : common = ⟨128,2187⟩ ∧ 16*common.a ≤ common.b := by decide

theorem noPerfectDecision (choice : History → Bool) :
    ∃ xs : List Bool, xs.length = 8 ∧
      let m := follow fair tilted seen.reverse common xs
      if choice seen.reverse then m.b < m.a else m.a < m.b := by
  cases h : choice seen.reverse
  · refine ⟨List.replicate 8 true, rfl, ?_⟩
    decide
  · refine ⟨List.replicate 8 false, rfl, ?_⟩
    decide

-- One trial for each of 16 alternatives, starting at the same history.
-- A ratio of 1024 (ten ideal bits) gives a family bound of 1/64.
theorem sixteen (p : Policy D) (qs : List (Policy D)) (n : Nat) (h : History)
    (count : qs.length = 16) :
    64 * (qs.map (fun q => crossing p q 1024 h start n)).sum ≤ D^n := by
  have h1 := family p qs 1024 n h
  rw [count] at h1
  omega

-- Keep the evidence experiment separate from exact ELF acceptance.
-- Common framing cancels. This criterion allows reader costs to fall too.
def accept (oldStream oldReader newStream newReader : Nat) :=
  newStream + newReader < oldStream + oldReader

theorem breakEven (oldStream oldReader newStream newReader commonBytes : Nat) :
    accept oldStream oldReader newStream newReader ↔
    newStream + newReader + commonBytes < oldStream + oldReader + commonBytes := by
  unfold accept
  omega

-- Recorded PR 243 prices. The arithmetic is certified here, not the input
-- measurements or the effect of a yet-unimplemented likelihood mixture.
theorem dampedGap :
    492973 + 15015 + 61369 = 492931 + 14817 + 61369 + 240 ∧
    ¬ accept 492931 14817 492973 15015 ∧
    accept 492931 14817 (492973 - 241) 15015 ∧
    ¬ accept 492931 14817 (492973 - 240) 15015 := by unfold accept; decide

end MinArc.LearningEvidence

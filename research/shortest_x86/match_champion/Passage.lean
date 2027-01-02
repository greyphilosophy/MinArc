import Std
namespace MinArc.Passage

structure Plan where
  context : Nat
  gate : Nat
  bits : Nat
  ways : Nat
  deriving DecidableEq, Repr

def plans : List Plan :=
  [3,5].flatMap fun l => [0,2].flatMap fun g =>
  [16,19].flatMap fun b => [1,2].map fun w => ⟨l,g,b,w⟩

theorem grid : plans.length = 16 ∧ plans.Nodup := by decide

def storage (p : Plan) := 2252812 + 4 * (2^p.bits * p.ways + 3)

theorem bounded : plans.all (fun p => decide
    (0 < p.context ∧ p.context + p.gate ≤ 64 ∧
      1 ≤ p.ways ∧ p.ways ≤ 2 ∧ storage p ≤ 6447128)) = true := by decide

-- n is the number of complete bytes. A live pointer denotes the byte
-- after an earlier matching suffix. Zero is reserved for misses.
abbrev Bytes := Nat → UInt8

def EqualSuffix (x : Bytes) (n i span : Nat) :=
  span ≤ i ∧ i < n ∧ ∀ j < span, x (n-1-j) = x (i-1-j)

theorem extend (x : Bytes) (n i s : Nat) (ok : EqualSuffix x n i s)
    (hit : x n = x i) : EqualSuffix x (n+1) (i+1) (s+1) := by
  obtain ⟨lo, hi, h⟩ := ok
  refine ⟨by omega, by omega, ?_⟩
  intro j hj
  cases j with
  | zero => exact hit
  | succ j =>
    rw [Nat.add_sub_cancel, Nat.add_sub_cancel, Nat.sub_succ, Nat.sub_succ i]
    simpa [Nat.sub_sub, Nat.add_comm] using h j (by omega)

theorem causal (x y : Bytes) (n i s : Nat) (ok : EqualSuffix x n i s)
    (prefixEq : ∀ j < n, x j = y j) : EqualSuffix y n i s ∧ x i = y i := by
  obtain ⟨lo, hi, h⟩ := ok
  refine ⟨⟨lo, hi, ?_⟩, prefixEq i hi⟩
  intro j hj
  rw [← prefixEq _ (by omega), ← prefixEq (i-1-j) (by omega)]
  exact h j hj

-- Bucket replacement is newest first, even during a live continuation.
def push (ways n : Nat) (old : List Nat) := (n :: old).take ways

theorem capacity (ways n : Nat) (old : List Nat) :
    (push ways n old).length ≤ ways := by simp [push]; omega

theorem earlier (ways n : Nat) (old : List Nat) (valid : ∀ i ∈ old, i < n)
    (i : Nat) (mem : i ∈ push ways n old) : i < n+1 := by
  rcases List.mem_cons.mp (List.mem_of_mem_take mem) with h | h
  · omega
  · exact Nat.lt.step (valid _ h)

structure Hit where
  pos : Nat
  span : Nat

def better (a b : Hit) := if a.span < b.span then b else a

theorem rank (a b : Hit) :
    (better a b).span = max a.span b.span ∧
    (a.span = b.span → better a b = a) := by
  unfold better
  split <;> constructor <;> first | rfl | omega | intro; rfl

theorem sound (a b : Hit) (x : Bytes) (n : Nat)
    (ha : EqualSuffix x n a.pos a.span) (hb : EqualSuffix x n b.pos b.span) :
    EqualSuffix x n (better a b).pos (better a b).span := by
  unfold better
  split <;> assumption

def suggest (x : Bytes) (length gate : Nat) (a : Hit) :=
  if length + gate ≤ a.span then some (x a.pos) else none

theorem stricter (x : Bytes) (l g g' : Nat) (a : Hit) (b : UInt8)
    (le : g ≤ g') (h : suggest x l g' a = some b) : suggest x l g a = some b := by
  unfold suggest at *
  split at h
  · rw [if_pos (by omega)]
    exact h
  · contradiction

-- A residual error may only be applied while the observed prefix agrees.
theorem mismatchStays (a b y z : Nat) (hy : y < 2) (hz : z < 2)
    (h : a ≠ b) : 2*a+y ≠ 2*b+z := by omega

def charge (main packed : Nat) := main + packed + 37467 + 4573 + 18249 + 1080

theorem net (m p m' p' : Nat) :
    charge m' p' < charge m p ↔ m' + p' < m + p := by unfold charge; omega

end MinArc.Passage

namespace MinArc.Passage

-- The legacy executable remains a complete option with no selector.
def choose (old : Nat) (xs : List Nat) := xs.foldl min old

theorem nonRegression (old : Nat) (xs : List Nat) : choose old xs ≤ old := by
  induction xs generalizing old with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (ih (min old x)) (Nat.min_le_left _ _)

theorem attained (old : Nat) (xs : List Nat) : choose old xs ∈ old :: xs := by
  induction xs generalizing old with
  | nil => exact List.mem_cons_self
  | cons x xs ih =>
    have h := ih (min old x)
    change choose (min old x) xs ∈ old :: x :: xs
    rcases List.mem_cons.mp h with eq | tail
    · rw [eq]
      rcases Nat.le_total old x with le | le
      · simp [Nat.min_eq_left le]
      · simp [Nat.min_eq_right le]
    · exact List.mem_cons_of_mem _ (List.mem_cons_of_mem _ tail)

theorem lower (old : Nat) (xs : List Nat) (v : Nat) (mem : v ∈ old :: xs) :
    choose old xs ≤ v := by
  induction xs generalizing old with
  | nil =>
    have eq : v = old := by simpa using mem
    exact Nat.le_of_eq eq.symm
  | cons x xs ih =>
    rcases List.mem_cons.mp mem with eq | rest
    · rw [eq]
      exact nonRegression _ _
    rcases List.mem_cons.mp rest with eq | tail
    · rw [eq]
      exact Nat.le_trans (nonRegression (min old x) xs) (Nat.min_le_right _ _)
    · exact ih _ (List.mem_cons_of_mem _ tail)

end MinArc.Passage

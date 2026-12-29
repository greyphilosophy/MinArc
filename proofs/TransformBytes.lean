import Std

/-!
Price a possible completion using only the high-byte exceptions already
seen. The full page length is fixed even when only a prefix is available.
Prices here exclude the control byte and transform descriptors.
-/
namespace MinArc.TransformBytes

abbrev Bytes := List UInt8

def high (k : Nat) (x : UInt8) := x.toNat / 2^k
def low (k : Nat) (x : UInt8) := x.toNat % 2^k

theorem splitInverse (k : Nat) (x : UInt8) :
    UInt8.ofNat (low k x + 2^k * high k x) = x := by
  rw [low, high, Nat.mod_add_div, UInt8.ofNat_toNat]

theorem highNonzero (k : Nat) (x : UInt8) : high k x ≠ 0 ↔ 2^k ≤ x.toNat := by
  unfold high
  constructor
  · intro h
    exact Nat.le_of_not_gt (fun lt => h (Nat.div_eq_of_lt lt))
  · intro h
    exact Nat.ne_of_gt (Nat.div_pos h (Nat.pow_pos (by decide)))

def exceptions (k : Nat) : Bytes → Nat
  | [] => 0
  | x :: xs => (if 2^k ≤ x.toNat then 1 else 0) + exceptions k xs

def extra (n e : Nat) : Nat :=
  if e = 0 then 0 else min ((n+7)/8 + e) (2 + 3*e)

def price (n k : Nat) (sample : Bytes) : Nat :=
  (n*k+7)/8 + extra n (exceptions k sample)

-- The fold starts with bit width zero, then offers each higher width.
def through (n : Nat) (sample : Bytes) : Nat → Nat
  | 0 => price n 0 sample
  | k+1 => min (through n sample k) (price n (k+1) sample)

def quote (n : Nat) (sample : Bytes) := through n sample 8

theorem attained (n : Nat) (sample : Bytes) (m : Nat) :
    ∃ k, k ≤ m ∧ through n sample m = price n k sample := by
  induction m with
  | zero => exact ⟨0, Nat.le_refl _, rfl⟩
  | succ m ih =>
    rw [through]
    rcases Nat.le_total (through n sample m) (price n (m+1) sample) with h | h
    · obtain ⟨k, hk, eq⟩ := ih
      exact ⟨k, Nat.le_succ_of_le hk, (Nat.min_eq_left h).trans eq⟩
    · exact ⟨m+1, Nat.le_refl _, Nat.min_eq_right h⟩

theorem throughLe (n : Nat) (sample : Bytes) (m k : Nat) (hk : k ≤ m) :
    through n sample m ≤ price n k sample := by
  induction m with
  | zero =>
    have : k = 0 := by omega
    simp [through, this]
  | succ m ih =>
    rw [through]
    by_cases h : k ≤ m
    · exact Nat.le_trans (Nat.min_le_left _ _) (ih h)
    · have : k = m+1 := by omega
      rw [this]
      exact Nat.min_le_right _ _

theorem exceptionsMono (k : Nat) {sample full : Bytes} (h : sample.Sublist full) :
    exceptions k sample ≤ exceptions k full := by
  induction h with
  | slnil => exact Nat.le_refl _
  | cons a _ ih =>
    rw [exceptions]
    exact Nat.le_trans ih (Nat.le_add_left _ _)
  | cons₂ a _ ih =>
    rw [exceptions, exceptions]
    exact Nat.add_le_add_left ih _

theorem extraMono (n : Nat) {e f : Nat} (le : e ≤ f) :
    extra n e ≤ extra n f := by
  unfold extra
  split <;> split <;> omega

theorem priceMono (n k : Nat) {sample full : Bytes} (h : sample.Sublist full) :
    price n k sample ≤ price n k full :=
  Nat.add_le_add_left (extraMono n (exceptionsMono k h)) _

-- Sampling must use actual output positions without replacement. No
-- extrapolation of their frequencies to the unobserved positions is needed.
theorem admissible (n k : Nat) {sample full : Bytes}
    (h : sample.Sublist full) (hk : k ≤ 8) :
    quote n sample ≤ price n k full :=
  Nat.le_trans (throughLe n sample 8 k hk) (priceMono n k h)

theorem quoteMono (n : Nat) {sample full : Bytes} (h : sample.Sublist full) :
    quote n sample ≤ quote n full := by
  obtain ⟨k, hk, eq⟩ := attained n full 8
  change quote n sample ≤ through n full 8
  rw [eq]
  exact admissible n k h hk

-- A group of widths is priced optimistically by combining its narrowest
-- low stream with the fewest exceptions, even when no width achieves both.
theorem widthMono {k highWidth : Nat} (le : k ≤ highWidth) (xs : Bytes) :
    exceptions highWidth xs ≤ exceptions k xs := by
  have h := Nat.pow_le_pow_right (n := 2) (by decide) le
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [exceptions]
    split <;> split <;> omega

theorem bandBound (n lo k hi : Nat) (sample : Bytes) (left : lo ≤ k) (right : k ≤ hi) :
    (n*lo+7)/8 + extra n (exceptions hi sample) ≤ price n k sample := by
  unfold price
  apply Nat.add_le_add _ (extraMono n (widthMono right sample))
  have := Nat.mul_le_mul_left n left
  omega

theorem exceptionLimit (k : Nat) (xs : Bytes) : exceptions k xs ≤ xs.length := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [exceptions, List.length_cons]
    split <;> omega

-- On a small sample the sparse quote for width 0 already beats every
-- positive-width low stream. The full page length remains fixed.
theorem narrowSample (n : Nat) (sample : Bytes)
    (short : 3*sample.length + 2 ≤ (n+7)/8) :
    quote n sample = price n 0 sample := by
  apply Nat.le_antisymm (throughLe n sample 8 0 (by decide))
  obtain ⟨k, _, eq⟩ := attained n sample 8
  change price n 0 sample ≤ through n sample 8
  rw [eq]
  by_cases zero : k = 0
  · simp [zero]
  have big := Nat.mul_le_mul_left n (show 1 ≤ k by omega)
  rw [Nat.mul_one] at big
  have small := exceptionLimit 0 sample
  unfold price
  rw [Nat.mul_zero, extra]
  split <;> omega

-- Delta encoding uses independent 16-bit lanes. The bias prevents a
-- borrow across lanes, and dropping the high byte gives subtraction mod 256.
theorem deltaLane (x b : UInt8) :
    1 ≤ x.toNat + 256 - b.toNat ∧ x.toNat + 256 - b.toNat ≤ 511 ∧
    (x.toNat + 256 - b.toNat) % 256 = (x - b).toNat := by
  have hx := x.toNat_lt
  have hb := b.toNat_lt
  rw [UInt8.toNat_sub]
  omega

inductive Op where
  | delta (lag : Nat)
  | xorLag (lag : Nat)
  | complement
  | reverseBits
  | zigzag
  | unzigzag
  | gray
  | ungray

def inverse : Op → Op
  | .zigzag => .unzigzag
  | .unzigzag => .zigzag
  | .gray => .ungray
  | .ungray => .gray
  | op => op

-- The history stores original input bytes, newest first.
def previous (lag : Nat) (history : Bytes) : UInt8 :=
  if lag = 0 ∨ history.length < lag then 0 else history.getD (lag-1) 0

def step (history : Bytes) (x : UInt8) : Op → UInt8
  | .delta lag => x - previous lag history
  | .xorLag lag => x ^^^ previous lag history
  | .complement => ~~~x
  | .reverseBits => UInt8.ofBitVec x.toBitVec.reverse
  | .zigzag => (x <<< 1) ^^^ (if x ≥ 128 then 255 else 0)
  | .unzigzag => (x >>> 1) ^^^ (if x &&& 1 = 1 then 255 else 0)
  | .gray => x ^^^ (x >>> 1)
  | .ungray =>
    let a := x ^^^ (x >>> 1)
    let b := a ^^^ (a >>> 2)
    b ^^^ (b >>> 4)

def undo (history : Bytes) (y : UInt8) : Op → UInt8
  | .delta lag => y + previous lag history
  | op => step history y (inverse op)

-- The kernel checks the five nontrivial unary identities on all 256 bytes.
private theorem byByte (p : UInt8 → Prop)
    (test : ∀ i : Fin 256, p (UInt8.ofNat i.val)) (x : UInt8) : p x := by
  have := test ⟨x.toNat, x.toNat_lt⟩
  simpa using this

theorem undoStep (op : Op) (h : Bytes) (x : UInt8) :
    undo h (step h x op) op = x := by
  cases op with
  | delta lag => exact UInt8.sub_add_cancel _ _
  | xorLag lag => simp [undo, step, inverse, UInt8.xor_assoc]
  | complement => simp [undo, step, inverse]
  | reverseBits => exact byByte (fun b => undo [] (step [] b .reverseBits) .reverseBits = b) (by decide +kernel) x
  | zigzag => exact byByte (fun b => undo [] (step [] b .zigzag) .zigzag = b) (by decide +kernel) x
  | unzigzag => exact byByte (fun b => undo [] (step [] b .unzigzag) .unzigzag = b) (by decide +kernel) x
  | gray => exact byByte (fun b => undo [] (step [] b .gray) .gray = b) (by decide +kernel) x
  | ungray => exact byByte (fun b => undo [] (step [] b .ungray) .ungray = b) (by decide +kernel) x

theorem stepUndo (op : Op) (h : Bytes) (y : UInt8) :
    step h (undo h y op) op = y := by
  cases op with
  | delta lag => exact UInt8.add_sub_cancel _ _
  | xorLag lag => exact undoStep (.xorLag lag) h y
  | complement => exact undoStep .complement h y
  | reverseBits => exact undoStep .reverseBits h y
  | zigzag => exact undoStep .unzigzag h y
  | unzigzag => exact undoStep .zigzag h y
  | gray => exact undoStep .ungray h y
  | ungray => exact undoStep .gray h y

def forward (op : Op) : Bytes → Bytes → Bytes
  | _, [] => []
  | h, x :: xs => step h x op :: forward op (x :: h) xs

def backward (op : Op) : Bytes → Bytes → Bytes
  | _, [] => []
  | h, y :: ys =>
    let x := undo h y op
    x :: backward op (x :: h) ys

theorem lagSeeds (op : Op) (lag : Nat) (h xs : Bytes) (n : Nat)
    (kind : op = .delta lag ∨ op = .xorLag lag)
    (enough : h.length + n ≤ lag) :
    (forward op h xs).take n = xs.take n := by
  induction n generalizing h xs with
  | zero => simp
  | succ n ih =>
    cases xs with
    | nil => simp [forward]
    | cons x xs =>
      have seed : previous lag h = 0 := if_pos (Or.inr (by omega))
      have same : step h x op = x := by rcases kind with rfl | rfl <;> simp [step, seed]
      have room : (x :: h).length + n ≤ lag := by simp; omega
      simp [forward, same, ih (x :: h) xs room]

theorem backwardForward (op : Op) (h xs : Bytes) :
    backward op h (forward op h xs) = xs := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [forward, backward, undoStep, ih]

theorem forwardBackward (op : Op) (h ys : Bytes) :
    forward op h (backward op h ys) = ys := by
  induction ys generalizing h with
  | nil => rfl
  | cons y ys ih => simp [forward, backward, stepUndo, ih]

theorem forwardTake (op : Op) (n : Nat) (h xs : Bytes) :
    forward op h (xs.take n) = (forward op h xs).take n := by
  induction n generalizing h xs with
  | zero => simp [forward]
  | succ n ih =>
    cases xs with
    | nil => simp [forward]
    | cons x xs => simp [forward, ih]

theorem forwardLength (op : Op) (h xs : Bytes) :
    (forward op h xs).length = xs.length := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [forward, ih]

def run : List Op → Bytes → Bytes
  | [], xs => xs
  | op :: ops, xs => run ops (forward op [] xs)

def restore : List Op → Bytes → Bytes
  | [], ys => ys
  | op :: ops, ys => backward op [] (restore ops ys)

theorem restoreRun (p : List Op) (xs : Bytes) : restore p (run p xs) = xs := by
  induction p generalizing xs with
  | nil => rfl
  | cons op ops ih => simp [restore, run, ih, backwardForward]

theorem runRestore (p : List Op) (ys : Bytes) : run p (restore p ys) = ys := by
  induction p generalizing ys with
  | nil => rfl
  | cons op ops ih => simp [restore, run, forwardBackward, ih]

theorem runAppend (p q : List Op) (xs : Bytes) : run (p ++ q) xs = run q (run p xs) := by
  induction p generalizing xs with
  | nil => rfl
  | cons op ops ih => simp [run, ih]

theorem restoreAppend (p q : List Op) (xs : Bytes) :
    restore (p ++ q) xs = restore p (restore q xs) := by
  induction p with
  | nil => rfl
  | cons op ops ih => simp [restore, ih]

theorem runLength (p : List Op) (xs : Bytes) : (run p xs).length = xs.length := by
  induction p generalizing xs with
  | nil => rfl
  | cons op ops ih => simp [run, ih, forwardLength]

theorem runTake (p : List Op) (n : Nat) (xs : Bytes) :
    run p (xs.take n) = (run p xs).take n := by
  induction p generalizing xs with
  | nil => rfl
  | cons op ops ih => simp [run, forwardTake, ih]

theorem prefixBound (p : List Op) (n : Nat) (xs : Bytes) :
    quote xs.length (run p (xs.take n)) ≤ quote xs.length (run p xs) := by
  rw [runTake]
  exact quoteMono _ (List.take_sublist _ _)

theorem restoreTake (p : List Op) (n : Nat) (ys : Bytes) :
    restore p (ys.take n) = (restore p ys).take n := by
  calc
    _ = restore p ((run p (restore p ys)).take n) := by rw [runRestore]
    _ = _ := by rw [← runTake, restoreRun]

theorem restoreLength (p : List Op) (ys : Bytes) :
    (restore p ys).length = ys.length := by
  rw [← runLength p (restore p ys), runRestore]

theorem noNewExceptions (k m : Nat) (ys : Bytes) :
    exceptions k (ys ++ List.replicate m 0) = exceptions k ys := by
  induction ys with
  | nil =>
    have pos : 0 < 2^k := Nat.pow_pos (by decide)
    induction m with
    | zero => rfl
    | succ m ih =>
      rw [List.nil_append] at ih
      simp [List.replicate_succ, exceptions, Nat.not_le_of_gt pos, ih]
  | cons y ys ih => simp [exceptions, ih]

theorem quoteZeros (n m : Nat) (ys : Bytes) :
    quote n (ys ++ List.replicate m 0) = quote n ys := by
  have same : ∀ k, through n (ys ++ List.replicate m 0) k = through n ys k := by
    intro k
    induction k with
    | zero => simp [through, price, noNewExceptions]
    | succ k ih => simp [through, price, noNewExceptions, ih]
  exact same 8

-- This bound is sharp for each fixed program given only the input prefix.
-- The preimage of its zero-extended output prefix attains it. Different
-- programs need not attain their bounds on the same continuation.
theorem prefixSharp (p : List Op) (n : Nat) (xs : Bytes) (fits : xs.length ≤ n) :
    ∃ full : Bytes, full.length = n ∧ full.take xs.length = xs ∧
      quote n (run p full) = quote n (run p xs) := by
  let zeros : Bytes := List.replicate (n - xs.length) 0
  refine ⟨restore p (run p xs ++ zeros), ?_, ?_, ?_⟩
  · rw [restoreLength, List.length_append, runLength, List.length_replicate]
    omega
  · rw [← restoreTake]
    have h : (run p xs ++ zeros).take xs.length = run p xs := by
      simpa only [runLength] using List.take_left (l₁ := run p xs) (l₂ := zeros)
    rw [h, restoreRun]
  · rw [runRestore]
    exact quoteZeros n _ _

end MinArc.TransformBytes

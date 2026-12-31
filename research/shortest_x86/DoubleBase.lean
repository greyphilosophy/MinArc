import Init
import Std.Tactic.BVDecide

namespace DoubleBase

-- Packed magnitude, with the high flag bits stripped.
def atom (base code : Nat) : Nat :=
  if code % 16 = 0 then 0 else 2 ^ (code % 16 - 1) * base ^ (code / 16)

theorem synthesis (base a b : Nat) (h : a < 6) :
    atom base (16*b+a+1) = 2^a * base^b := by
  have h₁ : (16*b+a+1)%16 = a+1 := by omega
  have h₂ : (16*b+a+1)/16 = b := by omega
  simp [atom, h₁, h₂]

-- The complete-file tournament includes the original untagged reader.
def best (old : Nat) : List Nat → Nat
  | [] => old
  | x::xs => min x (best old xs)

theorem retain (old : Nat) (xs : List Nat) : best old xs ≤ old := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (Nat.min_le_right _ _) ih

theorem discovery (old : Nat) (xs : List Nat) (x : Nat) (h : x ∈ xs) :
    best old xs ≤ x := by
  induction xs with
  | nil => simp at h
  | cons y ys ih =>
    rcases List.mem_cons.mp h with eq | rest
    · subst x; exact Nat.min_le_left _ _
    · exact Nat.le_trans (Nat.min_le_right _ _) (ih rest)

-- Local precision pays one byte for the second exponent pair.
theorem precision (single dual : Nat) :
    dual + 8 < single ↔ dual < single ∧ 8 < single - dual := by omega

def delta (p : UInt8) : List UInt8 → List UInt8
  | [] => []
  | x::xs => (x-p)::delta x xs

def undelta (p : UInt8) : List UInt8 → List UInt8
  | [] => []
  | x::xs => (x+p)::undelta (x+p) xs

theorem restore (xs : List UInt8) (p : UInt8) : undelta p (delta p xs) = xs := by
  induction xs generalizing p with
  | nil => rfl
  | cons x xs ih =>
    have h : x-p+p=x := by bv_decide
    simp [delta, undelta, h, ih]

def repeatMap (f : List UInt8 → List UInt8) : Nat → List UInt8 → List UInt8
  | 0, xs => xs
  | n+1, xs => f (repeatMap f n xs)

theorem recursive (xs : List UInt8) (n : Nat) :
    repeatMap (undelta 0) n (repeatMap (delta 0) n xs) = xs := by
  induction n generalizing xs with
  | zero => rfl
  | succ n ih =>
    have commute (ys : List UInt8) :
        repeatMap (delta 0) n (delta 0 ys) = delta 0 (repeatMap (delta 0) n ys) := by
      clear ih
      induction n with
      | zero => rfl
      | succ n step => exact congrArg (delta 0) step
    rw [repeatMap, repeatMap, ← commute, ih, restore]

-- Exponentiated empirical KL difference. Numerator/denominator is the
-- candidate likelihood divided by baseline likelihood for the same events.
theorem noIdealWin (num den cap overhead : Nat)
    (bound : num ≤ den * 2^cap) (paid : cap ≤ overhead) :
    num ≤ den * 2^overhead :=
  Nat.le_trans bound (Nat.mul_le_mul_left den (Nat.pow_le_pow_right (by decide) paid))

theorem roundUp (a b : Nat) (h : 0 < b) : a ≤ ((a+b-1)/b)*b := by
  have m := Nat.mod_lt (a+b-1) h
  have eq := Nat.mod_add_div (a+b-1) b
  rw [Nat.mul_comm]
  omega


-- For the concave log likelihood, assume an enclosing interval for the
-- scaled derivative at anchor a and the supporting-line inequality.
theorem intervalCap (a d lo hi slope gain : Int)
    (hd : -63 ≤ d ∧ d ≤ 63) (hs : lo ≤ slope ∧ slope ≤ hi)
    (line : gain ≤ (d-a)*slope) :
    gain ≤ max 0 (max ((-63-a)*lo) ((63-a)*hi)) := by
  by_cases h : d < a
  · have step := Int.mul_le_mul_of_nonpos_left (show d-a ≤ 0 by omega) hs.1
    by_cases l : lo < 0
    · have z := Int.mul_le_mul_of_nonpos_right (show -63-a ≤ d-a by omega)
        (show lo ≤ 0 by omega)
      omega
    · have z := Int.mul_nonpos_of_nonpos_of_nonneg
        (show d-a ≤ 0 by omega) (show 0 ≤ lo by omega)
      omega
  · have step := Int.mul_le_mul_of_nonneg_left hs.2 (show 0 ≤ d-a by omega)
    by_cases u : hi < 0
    · have z := Int.mul_nonpos_of_nonneg_of_nonpos
        (show 0 ≤ d-a by omega) (show hi ≤ 0 by omega)
      omega
    · have z := Int.mul_le_mul_of_nonneg_right (show d-a ≤ 63-a by omega)
        (show 0 ≤ hi by omega)
      omega

theorem reportedSlack :
    22 + (3*1002410751004874 + 2*1125899906842624 - 1) /
      (2*1125899906842624) = 24 := by decide


-- Exhaust the unsigned magnitude universe used by the reader. The extra
-- third atom here is a coverage witness only, not an emitted candidate.
def atoms : List Nat := [0,1,2,3,4,6,8,9,12,16,18,24,27,32,36,48,54]
def pair (n : Nat) : Bool :=
  atoms.any fun a => atoms.any fun b => a+b == n

theorem uncovered :
    ((List.range 64).filter fun n => !(pair n)) = [23,46,47,53,61] := by
  set_option maxRecDepth 4096 in
    decide +kernel

theorem cover (n : Nat) (h : n < 64) :
    ∃ a ∈ atoms, ∃ b ∈ atoms, ∃ c ∈ atoms, n = a+b+c := by
  have test : (List.range 64).all (fun x =>
      atoms.any fun a => atoms.any fun b => atoms.any fun c => x == a+b+c) = true := by
    set_option maxRecDepth 8192 in
      decide +kernel
  have found := List.all_eq_true.mp test n (List.mem_range.mpr h)
  simpa [List.any_eq_true] using found

end DoubleBase

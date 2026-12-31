import Std

/- A model of lossless predictive coding on fixed-width words.
   The predictor sees previously reconstructed words, newest first.
   Packet framing, byte shuffle, entropy coding and cost are separate. -/
namespace MinArc.Guild.Predictive

abbrev Words (w : Nat) := List (BitVec w)
abbrev Predictor (w : Nat) := Words w → BitVec w

variable {w : Nat}

def encode (p : Predictor w) (history : Words w) : Words w → Words w
  | [] => []
  | x :: xs => (x - p history) :: encode p (x :: history) xs

def decode (p : Predictor w) (history : Words w) : Words w → Words w
  | [] => []
  | r :: rs =>
    let x := r + p history
    x :: decode p (x :: history) rs

theorem recover (p : Predictor w) (h xs : Words w) :
    decode p h (encode p h xs) = xs := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [encode, decode, BitVec.sub_add_cancel, ih]

-- Different predictors can give different residuals and the same output.
theorem equivalent_recovery (p q : Predictor w) (h xs : Words w) :
    decode p h (encode p h xs) = decode q h (encode q h xs) := by
  rw [recover, recover]

-- Reusing the OLD residuals requires a stronger condition.
theorem reuse_residuals (p q : Predictor w) (agree : ∀ h, p h = q h)
    (h rs : Words w) : decode p h rs = decode q h rs := by
  rw [show p = q from funext agree]

-- A candidate rewrite of a two-lag predictor in modular word arithmetic.
theorem linear_extrapolation (x y : BitVec w) :
    (x + x) - y = x + (x - y) := by
  rw [BitVec.sub_eq_iff_eq_add, BitVec.add_assoc, BitVec.sub_add_cancel]

-- A causal two-tap predictor with Q28 coefficients. The signed interpretation
-- of a word and conversion back to a word are shared deterministic functions.
-- They need not be mutual inverses. A zero prediction seeds the first two rows.
def twoTap (value : BitVec w → Int) (word : Int → BitVec w)
    (width : Nat) (params : Nat → Int × Int × Nat) : Predictor w := fun h =>
  let (a, b, lag) := params (h.length % width)
  if h.length < 2 * width then 0 else
    let x := value (h[width-1]?.getD 0)
    let y := value (h[lag-1]?.getD 0)
    word ((a * x + b * y + 2^27) / 2^28)

theorem refit (value : BitVec w → Int) (word : Int → BitVec w)
    (width : Nat) (base refined : Nat → Int × Int × Nat) (xs : Words w) :
    let p := twoTap value word width base
    let q := twoTap value word width refined
    decode p [] (encode p [] xs) = decode q [] (encode q [] xs) :=
  equivalent_recovery _ _ _ _

end MinArc.Guild.Predictive

namespace MinArc.Guild.Predictive

-- Zigzag is applied to the full modular error, before separating bytes.
-- Inverting it restores the exact error used in the recovery theorem above.
theorem fold8 (e : UInt8) :
    let z := (e <<< 1) ^^^ ((0 : UInt8) - (e >>> 7))
    (z >>> 1) ^^^ ((0 : UInt8) - (z &&& 1)) = e := by bv_decide

theorem fold16 (e : UInt16) :
    let z := (e <<< 1) ^^^ ((0 : UInt16) - (e >>> 15))
    (z >>> 1) ^^^ ((0 : UInt16) - (z &&& 1)) = e := by bv_decide

theorem fold32 (e : UInt32) :
    let z := (e <<< 1) ^^^ ((0 : UInt32) - (e >>> 31))
    (z >>> 1) ^^^ ((0 : UInt32) - (z &&& 1)) = e := by bv_decide

-- The smaller implementation need only agree on visited histories.
def agreesOn (p q : Predictor w) (h : Words w) : Words w → Prop
  | [] => True
  | x :: xs => p h = q h ∧ agreesOn p q (x :: h) xs

theorem specialized (p q : Predictor w) (h xs : Words w)
    (same : agreesOn p q h xs) : decode q h (encode p h xs) = xs := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih =>
    rw [agreesOn] at same
    simp only [encode, decode, same.1, BitVec.sub_add_cancel, ih _ same.2]

end MinArc.Guild.Predictive

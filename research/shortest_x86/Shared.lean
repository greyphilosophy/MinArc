import Std

namespace Shared

-- The mask dictionary and all four predictor banks live in one reader.
structure Cost where
  code : Nat
  dictionary : Nat
  program : Nat
  seismicWithFlush : Nat

def price (c : Cost) :=
  c.code + c.dictionary + c.program + c.seismicWithFlush +
  (37781 + 497026 + 5702 + 18275)

theorem profitable (a b : Cost) :
    price b < price a ↔
    b.code + b.dictionary + b.program + b.seismicWithFlush <
    a.code + a.dictionary + a.program + a.seismicWithFlush := by
  exact Nat.add_lt_add_iff_right

-- Encoder and reader can independently keep or restart the two tables.
def boundary {C W : Type} (rc rw : Bool) (cold live : C × W) : C × W :=
  (if rc then cold.1 else live.1, if rw then cold.2 else live.2)

theorem synchronized {C W : Type} (rc rw : Bool) (cold x y : C × W)
    (same : x = y) : boundary rc rw cold x = boundary rc rw cold y := by
  rw [same]

-- With up to 8 bytes read, all sources of the lagged word precede i.
theorem causal (i distance j : Nat) (h : 8 ≤ distance)
    (k : distance ≤ i) (o : j < 8) : i - distance + j < i := by omega

-- Sharing maps all three byte lags to the same 2048-row bank.
def bank (tie : Bool) (lag byte bit : Nat) :=
  256 + (if tie then 0 else lag * 2048) + byte * 8 + bit

theorem bankBounds (tie : Bool) (lag byte bit : Nat)
    (l : lag < 3) (b : byte < 256) (p : bit < 8) :
    256 ≤ bank tie lag byte bit ∧ bank tie lag byte bit < 6400 := by
  cases tie <;> simp [bank] <;> omega

def route (x y : BitVec 64) (n : Nat) :=
  (x &&& ((1 <<< (8*n)) - 1)) ||| (y <<< (8*n))

-- SHL followed by SHRD retains n recent bytes and fills the rest
-- from the corresponding previous row, little endian.
def compact (x y : BitVec 64) (n : Nat) :=
  let s := 64 - 8*n
  ((x <<< s) >>> s) ||| (y <<< (64-s))

theorem equivalent (x y : BitVec 64) (n : Nat) (h : n = 1 ∨ n = 2 ∨ n = 3) :
    compact x y n = route x y n := by
  rcases h with rfl | rfl | rfl <;> unfold compact route <;> bv_decide

def minimum (p : Nat) (xs : List Cost) :=
  (xs.any fun x => decide (price x = p)) && xs.all fun x => decide (p ≤ price x)

theorem sound (p : Nat) (xs : List Cost) (ok : minimum p xs = true) :
    (∃ x ∈ xs, price x = p) ∧ ∀ x ∈ xs, p ≤ price x := by
  simpa [minimum,List.any_eq_true,List.all_eq_true] using ok

end Shared

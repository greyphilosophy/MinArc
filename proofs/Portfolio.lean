import Std

namespace MinArc.Portfolio

-- A hard restriction is admissible only when it agrees with the observed bit.
def restrictBit (hint : Option Bool) (q : Nat) : Nat :=
  match hint with
  | none => q
  | some b => if b then 2^30 else 0

theorem compatible (a b : Option Bool) (bit : Bool) (q : Nat)
    (ha : ∀ v, a = some v → v = bit) (hb : ∀ v, b = some v → v = bit) :
    restrictBit a (restrictBit b q) = restrictBit b (restrictBit a q) := by
  cases a with
  | none => rfl
  | some x =>
    cases b with
    | none => rfl
    | some y => rw [ha x rfl, hb y rfl]

-- Arithmetic restarts do not clear the lexical or error state.
def predict {S : Type} (score : S → Nat) (step : S → Bool → S) :
    S → List Bool → List Nat
  | _, [] => []
  | s, b :: bs => score s :: predict score step (step s b) bs

theorem carry {S : Type} (score : S → Nat) (step : S → Bool → S)
    (s : S) (left right : List Bool) :
    predict score step s (left ++ right) =
      predict score step s left ++ predict score step (left.foldl step s) right := by
  induction left generalizing s with
  | nil => rfl
  | cons b bs ih => simp [predict, ih]

-- Distinct specialist groups cannot evict one another's tagged counters.
def slot (i hash : Nat) := i / 4 * 524288 + hash / 8192
theorem separate (i j h g : Nat) (before : i / 4 < j / 4) (hh : h < 2^32) :
    slot i h < slot j g := by
  unfold slot
  omega

theorem prefixIndex (pre : Nat) (high : Bool) (hp : pre < 256) :
    pre + 256 * high.toNat < 512 := by
  cases high <;> simp <;> omega

-- Rounded five-way calibration and subsequent midpoint remain in Q16.
def calibrate (a b c d e : Nat) := (6*a + 6*b + 3*c + 2*d + 2*e + 9) / 19
def alternate (a b c d e : Nat) := (7*a + 5*b + 3*c + 2*d + 2*e + 9) / 19
theorem blend (a b c d e : Nat)
    (ha : a ≤ 65536) (hb : b ≤ 65536) (hc : c ≤ 65536)
    (hd : d ≤ 65536) (he : e ≤ 65536) :
    (calibrate a b c d e + alternate a b c d e + 1) / 2 ≤ 65536 := by
  unfold calibrate alternate
  omega

-- Consecutive lag-k XORs reduce to one lag-2k probe, with zero prehistory.
theorem foldLag (x y z : BitVec 8) :
    (x ^^^ y) ^^^ (y ^^^ z) = x ^^^ z := by bv_decide

structure Price where
  guidance : Nat
  stream : Nat
  reader : Nat
  deriving DecidableEq

def total (x : Price) := x.guidance + x.stream + x.reader

theorem complete (rows : List Price) (winner : Price) (present : winner ∈ rows)
    (checked : rows.all (fun r => decide (total winner ≤ total r)) = true) :
    winner ∈ rows ∧ ∀ r ∈ rows, total winner ≤ total r := by
  exact ⟨present, fun r hr => of_decide_eq_true (List.all_eq_true.mp checked r hr)⟩

end MinArc.Portfolio

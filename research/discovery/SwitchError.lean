import Std

namespace SwitchError

-- Enumerate supports containing register bit zero and two or three other taps.
def taps : List Nat := [1,2,3,4,7,8,15,16,23,24,31]
def subsets : Nat → List Nat → List (List Nat)
  | 0, _ => [[]]
  | _+1, [] => []
  | n+1, a::xs => ((subsets n xs).map (a :: ·)) ++ subsets (n+1) xs

def candidates := ((subsets 2 taps) ++ (subsets 3 taps)).map (0 :: ·)
set_option maxRecDepth 8192 in
set_option maxHeartbeats 2000000 in
theorem higherOrder : candidates.length = 220 := by decide

def parity (history : Nat → Bool) (mask : List Nat) :=
  mask.foldr (fun i b => history i ^^ b) false

theorem annihilates (history : Nat → Bool) (s : List Nat) :
    parity history (0::s) = false ↔ history 0 = parity history s := by
  change (history 0 ^^ parity history s) = false ↔ _
  cases history 0 <;> cases parity history s <;> decide

def key (x y z : Bool) := x.toNat + 2*y.toNat + 4*z.toNat

theorem joint (x y z : Bool) :
    key x y z < 8 ∧ key x y z % 2 = x.toNat ∧
    key x y z / 2 % 2 = y.toNat ∧ key x y z / 4 = z.toNat := by
  cases x <;> cases y <;> cases z <;> decide

def full : Nat := 1073741824
def stage (prior q expected observed : Nat) :=
  let p := if q > full/2 then full-q else q
  let ratio := p*(prior*65536+observed)/(prior*65536+expected)
  let z := max (max 1 (p/2)) (min (min (full-1) (2*p+1)) ratio)
  if q > full/2 then full-z else z

theorem interior (prior q e m : Nat) (h : q ≤ full) :
    0 < stage prior q e m ∧ stage prior q e m < full := by
  unfold stage full
  unfold full at h
  by_cases ha : q > 1073741824/2 <;> simp only [ha, if_true, if_false] <;> omega

def cascade (prior : Nat) : List (Nat × Nat) → Nat → Nat
  | [], q => q
  | (e,m)::xs, q => cascade prior xs (stage prior q e m)

theorem recursive (prior q : Nat) (xs : List (Nat × Nat)) (h : 0 < q ∧ q < full) :
    0 < cascade prior xs q ∧ cascade prior xs q < full := by
  induction xs generalizing q with
  | nil => exact h
  | cons head xs ih =>
    rcases head with ⟨e,m⟩
    exact ih _ (interior prior q e m (Nat.le_of_lt h.2))

-- Both correction stages learn from the decoded bit and their own input side.
def mistakes (prior : Nat) (bit : Bool) : List (Nat × Nat) → Nat → List Bool
  | [], _ => []
  | (e,m)::xs, q => (bit ^^ decide (q > full/2)) :: mistakes prior bit xs (stage prior q e m)

theorem stageCount (prior : Nat) (bit : Bool) (xs : List (Nat × Nat)) (q : Nat) :
    (mistakes prior bit xs q).length = xs.length := by
  induction xs generalizing q with
  | nil => rfl
  | cons head xs ih => rcases head with ⟨e,m⟩; simp [mistakes, ih]

-- The OCSW base update is a projection of the extended state transition.
variable {S C : Type} (base : S → Bool → S) (train : S → C → Bool → C)

def extend (state : S × C) (bit : Bool) : S × C :=
  (base state.1 bit, train state.1 state.2 bit)

theorem baseUnchanged (s : S × C) (bits : List Bool) :
    (bits.foldl (extend base train) s).1 = bits.foldl base s.1 := by
  induction bits generalizing s with
  | nil => rfl
  | cons b bs ih => exact ih (extend base train s b)

-- Exact comparison of sample and population means, scaled by the sample count.
def scaledError (sample rest n k : Int) := (n+k)*sample - n*(sample+rest)
theorem sampling (sample rest n k : Int) :
    scaledError sample rest n k = k*sample - n*rest := by
  simp only [scaledError, Int.add_mul, Int.mul_add]
  omega

-- A bounded discrepancy is needed for a sign certificate.
theorem robust (estimate actual error : Int)
    (bound : actual - estimate ≤ error) (margin : estimate + error < 0) :
    actual < 0 := by omega

-- Restart framing: two closing bits per interval, one final 32-bit guard.
def framed (renorm tags intervals : Nat) :=
  (renorm + tags + intervals*2 + 32 + 7)/8

theorem padding (r t n : Nat) :
    r+t+n*2+32 ≤ framed r t n * 8 ∧ framed r t n * 8 < r+t+n*2+40 := by
  unfold framed
  omega

end SwitchError

namespace SwitchError
-- Calgary-specific measurements in original run order. Every image
-- additionally carries the same 107-byte configuration and grid ID.
def ledger : List (Nat × Nat) := [
  (622961, 9268), (622617, 9636), (622624, 9636), (622554, 9668),
  (622746, 9732), (622721, 9764), (622647, 9636), (622630, 9636),
  (622627, 9636), (622639, 9636), (622649, 9636), (622634, 9636),
  (622626, 9636), (622622, 9636), (622631, 9636), (622665, 9636),
  (622651, 9636), (622640, 9636), (622635, 9636), (622638, 9636),
  (622614, 9668), (622576, 9668), (622549, 9668), (622562, 9668),
  (622616, 9668), (622573, 9668), (622543, 9668), (622531, 9668),
  (622536, 9668), (622629, 9668), (622586, 9668), (622556, 9668),
  (622538, 9668), (622538, 9668)]

def price (row : Nat × Nat) := row.1 + 107 + row.2

theorem measured : ledger.length = 34 ∧ (622531,9668) ∈ ledger ∧
    price (622531,9668) = 632306 ∧
    (∀ r ∈ ledger, 632306 ≤ price r) ∧
    price (622961,9268) - price (622531,9668) = 30 := by decide

theorem tunedFraming :
    framed 4979565 261 192 = 622531 ∧
    framed 4983009 261 192 = 622961 := by decide
end SwitchError

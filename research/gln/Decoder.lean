import Switch

namespace Gln.Decoder
open Gln.Switch

-- The fitted part is untouched. Specializing the region width in the
-- reader removes exactly the wire identifier, without changing stream data.
def expand (grid : UInt8) (fields stream : List UInt8) := fields ++ grid :: stream

theorem omit_grid (grid : UInt8) (fields stream : List UInt8) :
    (expand grid fields stream).drop (fields.length+1) = stream ∧
    (expand grid fields stream).length = (fields ++ stream).length + 1 := by
  simp [expand, List.drop_succ_cons, ← List.drop_drop]
  <;> omega

-- Directly index each two-bit action in an MSB-first byte.
theorem action_index (j : Nat) :
    2*j/8 = j/4 ∧ (2*j)%8 = 2*(j%4) ∧ 6-2*(j%4) < 8 := by omega

def single (m : Mask) (ds : Channel → Int) (index qp : Int)
    (fine : Int → Int) (choice : Fin 4) : Int :=
  let z := score m ds index - 4096
  if choice.val = 1 then qp * 16384
  else if choice.val ≥ 2 then
    fine (clip (4096 + (z*(if choice.val = 2 then 15 else 17)).tdiv 16))
  else fine (4096+z)

theorem single_eq (m : Mask) (ds : Channel → Int) (index qp : Int)
    (fine : Int → Int) (choice : Fin 4) :
    (forecasts m ds index qp fine)[choice.val]? = some (single m ds index qp fine choice) := by
  have h : ∀ c : Fin 4, c = 0 ∨ c = 1 ∨ c = 2 ∨ c = 3 := by decide
  rcases h choice with rfl|rfl|rfl|rfl <;> rfl

-- Population count is used on a byte XOR only.
def ones (x : Nat) := [0,1,1,2,1,2,2,3,1,2,2,3,2,3,3,4].getD x 0
def population (x : Nat) (n : Nat) :=
  ((List.range n).map fun i => (x.testBit i).toNat).sum
set_option maxHeartbeats 4000000 in
theorem nibble_count : ∀ x : B,
    ones (x.val % 16) + ones (x.val / 16) = population x.val 8 := by decide +kernel

-- A divisor contributes to exactly its positive multiples. The sieve
-- accumulates only the low byte, including the factor 240 for E4.
theorem visit (d n : Nat) (hn : n > 0) :
    n % d = 0 ↔ ∃ k : Nat, k > 0 ∧ n = d*k := by
  constructor
  · intro h
    obtain ⟨k,rfl⟩ := Nat.dvd_of_mod_eq_zero h
    exact ⟨k, Nat.pos_of_ne_zero (by intro e; simp [e] at hn), rfl⟩
  · rintro ⟨k,_,rfl⟩
    exact Nat.mod_eq_zero_of_dvd ⟨k,rfl⟩

def accum (scale : Nat) : List Nat → Nat
  | [] => 0
  | x::xs => (scale*x + accum scale xs)%256

theorem low_byte (s : Nat) (xs : List Nat) :
    accum s xs = (s*xs.sum)%256 := by
  induction xs with
  | nil => simp [accum]
  | cons x xs ih =>
    rw [accum, ih, List.sum_cons, Nat.mul_add, Nat.add_mod_mod]

def visits (f : Nat → Nat) (m : Nat) :=
  (List.range m).map fun i => if m % (i+1) = 0 then f (i+1) else 0

theorem generated (m : Nat) :
    accum 1 (visits (fun _ => 1) m) = d2 m % 256 ∧
    accum 240 (visits (fun d => d^3) m) = e4 m % 256 := by
  simp [low_byte, d2, e4, divSum, visits]

-- The six offers in each row are stock, fixed, single, sieve, compact,
-- layout. All specialize the same preselected grid except stock.
abbrev Profile := Fin 6
def payload (n bits : Nat) (p : Profile) :=
  10 + (n+32767)/32768 + (bits+39)/8 + (if p.val = 0 then 1 else 0)

def cost (n bits reader : Nat) (p : Profile) := reader + payload n bits p

theorem saved (n bits reader : Nat) (p : Profile) (h : p.val ≠ 0) :
    cost n bits reader p + 1 = imageCost n reader bits := by
  simp [cost, payload, imageCost,h]
  omega

structure Price where
  reader : Nat
  packet : Nat
  image : Nat

def valid (n bits best : Nat) (p : Profile) (offer : Price) : Bool :=
  offer.packet == payload n bits p &&
  offer.image == cost n bits offer.reader p &&
  best <= offer.image

theorem lowerBound (n bits best : Nat) (p : Profile) (offer : Price)
    (h : valid n bits best p offer) : best ≤ offer.image := by
  simp only [valid, Bool.and_eq_true, decide_eq_true_eq] at h
  exact h.2

end Gln.Decoder

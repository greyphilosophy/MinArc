import Std
namespace StreamAttack

-- The five wrapped files contain only seven-bit characters. A marker
-- reserves the high bit and stores the already known context.
def marker (context : Nat) := 128 + context
theorem unambiguous (c ctx : Nat) (hc : c < 128) (hk : ctx < 20) :
    c < marker ctx ∧ marker ctx < 256 ∧ marker ctx - 128 = ctx := by
  unfold marker
  omega

-- A newline decision replaces a marker without shifting any later word.
def restore (wrap : Bool) := if wrap then 10 else 32
theorem boundary (wrap : Bool) : restore wrap ≤ 32 := by cases wrap <;> decide

def wordLength : List Nat → Nat
  | [] => 0
  | c::xs => if 32 < c ∧ c < 128 then wordLength xs + 1 else 0

theorem lookahead (xs : List Nat) (ctx : Nat) (wrap : Bool) :
    wordLength (marker ctx :: xs) = wordLength (restore wrap :: xs) := by
  have a : ¬(32 < marker ctx ∧ marker ctx < 128) := by unfold marker; omega
  have b := boundary wrap
  simp [wordLength,a,Nat.not_lt.mpr b]

def address (column word scale stride ctx : Nat) :=
  min 100 (column + word * scale / 4) / stride * 32 + ctx

theorem bounded (column word scale stride ctx : Nat)
    (hs : stride = 2 ∨ stride = 3 ∨ stride = 5) (hc : ctx < 20) :
    address column word scale stride ctx < 2048 := by
  unfold address
  rcases hs with rfl | rfl | rfl <;> omega

-- Physical accounting includes the entire unchanged loader and both
-- unaffected streams. The measurements themselves come from the linker.
def price (packed main side : Nat) := 1102 + packed + main + side + 37781 + 18275
theorem saving :
    price 12736 497026 5702 = price 12794 497026 5242 + 402 := by decide
end StreamAttack

import Plasticity

namespace MinArc.RegionalMixer
open MinArc.Plasticity

-- The specialized reader zero-initializes the entire Expert. Its warmup
-- replaces the book1 early/late switch, so the common early flag is false.
structure Monitor where
  state : State := ⟨0,0,0,0,0⟩
  partialLoss : Nat := 0

def observed (z : Float32) (one : Bool) :=
  let bounded := if z > 12 then 12 else if z < -16 then -16 else z
  let exponent := (bounded * 8388608).toInt32.toInt
  let m := Float32.ofBits (UInt32.ofNat (0x3f800000 + exponent).toNat)
  (if one then m else 1) / (1 + m)

def push (threshold pos node raw : Nat) (m : Monitor) : Monitor :=
  let loss := m.partialLoss + charge raw
  if node < 128 then ⟨m.state,loss⟩
  else ⟨step threshold pos false m.state loss,0⟩

-- Quarter units. A 4x boost and 1/4x damping use the exact same clock.
def gain (factor : Nat) (m : Monitor) := if m.state.left > 0 then factor else 4

theorem initial : safe ({} : Monitor).state := by unfold safe; decide

theorem delayed (t pos node raw factor : Nat) (m : Monitor) (h : node < 128) :
    gain factor (push t pos node raw m) = gain factor m := by simp [push,h,gain]

theorem partialBound (t pos node raw n : Nat) (m : Monitor)
    (h : m.partialLoss ≤ n * 8192) :
    (push t pos node raw m).partialLoss ≤ (n+1)*8192 := by
  have := boundedCharge raw
  simp only [push]
  split <;> simp only <;> omega

theorem finishByte (t pos node raw : Nat) (m : Monitor)
    (h : 128 ≤ node) (s : safe m.state) (p : m.partialLoss ≤ 7*8192) :
    safe (push t pos node raw m).state ∧ (push t pos node raw m).partialLoss = 0 := by
  have := boundedCharge raw
  simp only [push, if_neg (Nat.not_lt.mpr h)]
  exact ⟨bounded _ _ _ _ _ s (by omega),trivial⟩

theorem warmup (s : State) (pos t x : Nat) (h : pos < 4096) :
    alarm s x t pos false = false := by simp [alarm,Nat.not_le.mpr h]

-- One bank per mixer slot, not per hashed row. Even when two slots refer
-- to the same row, their monitor registers are separate.
def advance (t pos node : Nat) (m : Fin 16 → Monitor) (x : Fin 16 → Nat)
    (i : Fin 16) := push t pos node (x i) (m i)

theorem localUpdate (t pos node : Nat) (m : Fin 16 → Monitor)
    (x y : Fin 16 → Nat) (i : Fin 16) (h : x i = y i) :
    advance t pos node m x i = advance t pos node m y i := by simp [advance,h]

theorem noOverflow (s : State) (x : Nat) (hs : safe s) (hx : x ≤ 65536) :
    31*s.fast+x < 2^32 ∧ 511*s.slow+x < 2^32 ∧ 63*s.persistence+512 < 2^32 ∧
    20*fast s x < 2^32 ∧ 20*slow s x+37*512 < 2^32 := by
  unfold safe at hs
  unfold fast slow
  omega

end MinArc.RegionalMixer

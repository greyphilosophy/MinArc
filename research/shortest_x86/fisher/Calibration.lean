import Std

namespace NeuralCalibration

-- Exact integer properties of the contexts and adjacent interpolation cells.
def contexts (pre order hist : Nat) :=
  (pre, 256 + (pre * 8 + order) % 256, 512 + hist % 256)

theorem disjoint (pre order hist : Nat) (hp : pre < 256) :
    let c := contexts pre order hist
    c.1 < c.2.1 ∧ c.2.1 < c.2.2 ∧ c.2.2 < 768 := by
  simp only [contexts]
  omega

-- stretchOdds subtracts binary32 representations of odd integers 1..8191.
theorem slots (a b : Int) (ha : 0x3f800000 ≤ a ∧ a < 0x46000000)
    (hb : 0x3f800000 ≤ b ∧ b < 0x46000000) :
    let slot := (a - b + 16 * 8388608) / 8388608
    0 ≤ slot ∧ slot + 1 < 33 := by
  dsimp
  omega

-- Linear interpolation and credit assignment, in units of 1/scale.
def blend (left right : Int) (f scale : Int) :=
  left * (scale - f) + right * f

theorem credit (err f scale : Int) :
    blend err err f scale = err * scale := by
  unfold blend
  rw [Int.mul_sub, Int.sub_add_cancel]

-- The floating recurrence in the reader, before approximate normalization.
def curvature (d p h : Float32) :=
  d * 0.99609375 + p * (1 - p) * h * h

def invBits (bits : Nat) := 0x5f3759df - bits / 2

theorem positiveGain (bits : Nat) (h : 0x3f800000 ≤ bits ∧ bits ≤ 0x7f800000) :
    0 < invBits bits ∧ invBits bits < 0x3f800000 := by
  unfold invBits
  omega

def correct (d w p h y : Float32) :=
  let next := curvature d p h
  let bits := (1 + next * 0.0625).toBits.toNat
  let gain := Float32.ofBits (UInt32.ofNat (invBits bits))
  (next, w + (y - p) * 0.00390625 * h * gain)

def interpolate (f : Float32) (cell : Float32 × Float32) :=
  cell.1 * (1 - f) + cell.2 * f

def calibrate (p f : Float32) (a b c : Float32 × Float32) :=
  let dz := interpolate f a + interpolate f b + interpolate f c
  let limited := if dz > 4 then 4 else if dz < -4 then -4 else dz
  let gain := Float32.ofBits (UInt32.ofNat
    (0x3f800000 + (limited * 8388608).toInt32.toInt).toNat)
  let odds := p * gain
  odds / (odds + (1 - p))

def adjust (a b f p y : Float32) :=
  let e := (y - p) * 0.015625
  (a + e * (1 - f), b + e * f)

-- Same forecasts and decoded bits give identical causal state trajectories.
theorem replay {S : Type} (step : S → Bool → S) (bits : List Bool)
    (a b : S) (same : a = b) : bits.foldl step a = bits.foldl step b := by
  rw [same]

end NeuralCalibration

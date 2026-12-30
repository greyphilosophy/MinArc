import Std

namespace ShortestX86.Automatic

-- Emission settles the new bit and every previously pending complement.
-- An underflow renormalization instead defers one complement.
def floorBytes (sent pending : Nat) := (sent + pending + 34 + 7) / 8

theorem finish (sent pending : Nat) :
    floorBytes sent pending = (sent + 1 + (pending + 1) + 32 + 7) / 8 := by
  unfold floorBytes
  omega

theorem emit (sent pending : Nat) :
    floorBytes sent pending ≤ floorBytes (sent + 1 + pending) 0 := by
  unfold floorBytes
  omega

theorem defer (sent pending : Nat) :
    floorBytes sent pending ≤ floorBytes sent (pending + 1) := by
  unfold floorBytes
  omega

theorem cutoff (sent pending finalBits reader incumbent : Nat)
    (monotone : sent + pending ≤ finalBits)
    (stop : incumbent ≤ reader + floorBytes sent pending) :
    incumbent ≤ reader + floorBytes finalBits 0 := by
  unfold floorBytes at *
  omega

theorem atStart (reader incumbent : Nat) :
    incumbent ≤ reader + floorBytes 0 0 ↔ incumbent ≤ reader + 5 := by
  simp [floorBytes]

theorem strict (reader incumbent payload : Nat) (pos : 0 < payload) :
    reader + payload < incumbent ↔ payload ≤ incumbent - reader - 1 := by omega

theorem crossover (d o : Nat) : 2372 + o < 1787 + d ↔ o + 586 ≤ d := by omega

def select (incumbent reader payload : Nat) :=
  if reader + payload < incumbent then reader + payload else incumbent

theorem noRegression (incumbent reader payload : Nat) :
    select incumbent reader payload ≤ incumbent := by
  unfold select
  split <;> omega

example : select 1022532 2372 654257 = 656629 := by decide
example : select 4230 2372 2240 = 4230 := by decide
example : select 4230 2372 1858 = 4230 := by decide

end ShortestX86.Automatic

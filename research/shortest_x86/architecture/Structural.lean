import Init
namespace Structural

structure Delimiter where
  opener : Fin 256
  closer : Fin 256

def advance (p : Delimiter) (depth : Nat) (c : Fin 256) : Nat :=
  if p.opener = p.closer then
    if c = p.opener then depth ^^^ 1 else depth
  else if c = p.opener then depth + 1
  else if c = p.closer then depth - 1 else depth

def observe (p : Delimiter) (depth pre : Nat) (history : Fin 256) :=
  if pre = 1 then advance p depth history else depth

theorem stableInsideByte (p : Delimiter) (d pre : Nat) (h : Fin 256)
    (inside : pre ≠ 1) : observe p d pre h = d := if_neg inside

theorem balanced (p : Delimiter) (d : Nat) (distinct : p.opener ≠ p.closer) :
    advance p (advance p d p.opener) p.closer = d := by
  simp [advance, distinct, Ne.symm distinct]

def historyRow (d h : Nat) := 577 + (h ^^^ (d * 128)) % 256
def correctionRow (d : Nat) := d % 2

theorem boundedHistory (d h : Nat) : historyRow d h < 833 := by
  unfold historyRow
  exact Nat.add_lt_add_left (Nat.mod_lt _ (by decide : 0 < 256)) 577

theorem boundedCorrection (d : Nat) : correctionRow d < 2 :=
  Nat.mod_lt _ (by decide)

def bill (payload reader : Nat) := 1082 + 37781 + 4573 + 18253 + payload + reader

theorem retain (incumbent candidate : Nat) :
    (if candidate < incumbent then candidate else incumbent) ≤ incumbent := by
  split
  · exact Nat.le_of_lt (by assumption)
  · exact Nat.le_refl _

-- Measured packet lengths. The acquisition of these constants is external.
theorem measuredMinimum :
  (571265 ≤ bill 496335 13241) ∧
  (571265 ≤ bill 496342 13278) ∧
  (571265 ≤ bill 496338 13277) ∧
  (571265 ≤ bill 496345 13276) ∧
  (571265 ≤ bill 496341 13277) ∧
  (571265 ≤ bill 496341 13257) ∧
  (571265 ≤ bill 496344 13256) ∧
  (571265 ≤ bill 496342 13257) ∧
  (571265 ≤ bill 496345 13252) := by decide

end Structural

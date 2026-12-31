import Std

namespace Comparison

-- A package can change the ordering of two underlying executables.
structure Entry where
  raw : Nat
  archive : Nat

def mills : Entry := ⟨574462,574266⟩
def szewczyk : Entry := ⟨578044,567847⟩

theorem reversal : mills.raw < szewczyk.raw ∧ szewczyk.archive < mills.archive :=
  by decide

-- Given a finite lower bound, a strictly cheaper program on the same
-- contract cannot belong to that family.
theorem outside {A : Type} (price : A → Nat → Prop) (m witness : Nat)
    (lower : ∀ a c, price a c → m ≤ c) (h : witness < m) :
    ¬∃ a, price a witness := by
  rintro ⟨a,ha⟩
  exact Nat.not_le.mpr h (lower a _ ha)

-- This works for any split of physical bytes, irrespective of how data
-- and code are assigned to the shared suffix.
theorem savings (ours theirs gained spent : Nat) :
    ours + spent < theirs + gained ↔ ours + spent + 1 ≤ theirs + gained := by omega

theorem cross : 497920+5702+37783+18275+12831+1696+255 = mills.raw := by decide

theorem suffix :
    533119 + 35763 = 568882 ∧ 533119 + 15328 = 548447 ∧
    555799 + 26844 = 582643 ∧ 555799 + 14622 = 570421 ∧
    555056 + 22988 = 578044 ∧ 555056 + 12791 = 567847 := by decide

-- Hold the four measured streams fixed, including the complete side data.
-- The embedded seismic headers remain charged to the packed reader.
def fixedBytes : Nat := 497190+5702+37783+18275

theorem readerBudget (reader : Nat) :
    (fixedBytes+reader < 568882 ↔ reader ≤ 9931) ∧
    (fixedBytes+reader < 566754 ↔ reader ≤ 7803) ∧
    (fixedBytes+reader < 561105 ↔ reader ≤ 2154) := by
  unfold fixedBytes
  omega

-- Even a zero-cost reader cannot reach the 511909 target by layout alone.
theorem requiredStreamReduction (stream reader : Nat)
    (eligible : stream+reader ≤ 511909) :
    47041+reader ≤ fixedBytes-stream := by
  unfold fixedBytes
  omega

theorem fixedExclusion (reader : Nat) : 511909 < fixedBytes+reader := by
  unfold fixedBytes
  omega

end Comparison

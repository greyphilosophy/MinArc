import Std

namespace Distant

abbrev Memory := Nat → UInt8

structure Op where
  dst : Nat
  src : Nat
  distinct : dst ≠ src

def applyOp (op : Op) (m : Memory) : Memory :=
  fun i => if i = op.dst then m i ^^^ m op.src else m i

theorem cancel (x y : UInt8) : (x ^^^ y) ^^^ y = x := by bv_decide

theorem twice (op : Op) (m : Memory) : applyOp op (applyOp op m) = m := by
  funext i
  by_cases h : i = op.dst
  · subst i
    simp [applyOp, Ne.symm op.distinct, cancel]
  · simp [applyOp, h]

-- Any schedule of in-place byte edits, including overlapping near-copies.
theorem invert (ops : List Op) (m : Memory) :
    ops.reverse.foldl (fun s o => applyOp o s)
      (ops.foldl (fun s o => applyOp o s) m) = m := by
  induction ops generalizing m with
  | nil => rfl
  | cons o os ih => simp [List.foldl_append, ih, twice]

theorem affine (a b c : Int) (h : a + c = 2 * b) :
    a + (b-a) = b ∧ a + 2*(b-a) = c := by omega

theorem retain (packet reader newPacket newReader : Nat) :
    min (packet + reader) (newPacket + newReader) ≤ packet + reader :=
  Nat.min_le_left _ _

end Distant

-- Only the two recorded builds. Byte counts are measurement inputs.
theorem Distant.measured :
    min (676391 + 3289) (676175 + 3369) = 679544 ∧
    679544 + 136 = 679680 := by decide

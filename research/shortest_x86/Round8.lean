import Std

namespace PrefixModel

theorem bank (b : Fin 8) (a c d : Fin 256) :
    256+a.val*8+b.val < 2304 ∧
    2304+c.val*8+b.val < 4352 ∧
    4352+d.val*8+b.val < 6400 := by omega

theorem subset (width k : Nat) (h : k < width) (hw : width ≤ 32) :
    k < 32 := by omega

-- Repacking the prefix leaves the arithmetic tail unchanged.
theorem suffix (packed tail : List UInt8) :
    (packed ++ tail).drop packed.length = tail := by simp

theorem account (stub packed tail : List UInt8) :
    (stub ++ packed ++ tail).length = stub.length + packed.length + tail.length := by simp [Nat.add_assoc]

theorem family : 1+4*3*2*4=97 := by decide
end PrefixModel

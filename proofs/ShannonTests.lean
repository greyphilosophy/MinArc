import Shannon
open Shannon

private theorem exactLength (w t k : Nat) (hw : 0 < w)
    (lo : 2^k*w < t) (hi : t ≤ 2^(k+1)*w) : lengthBits w t = k+1 := by
  have upper := (length_spec w t (k+1) hw).mpr ((wholeBits _ _ _).mpr hi)
  have lower : ¬ lengthBits w t ≤ k :=
    fun h => Nat.not_le_of_gt lo ((wholeBits _ _ _).mp ((length_spec _ _ _ hw).mp h))
  omega

example : lengthBits 1 1 = 0 := by simp [lengthBits]
example : lengthBits 1 3 = 2 := exactLength 1 3 1 (by decide) (by decide) (by decide)
example : lengthBits 1 4 = 2 := exactLength 1 4 1 (by decide) (by decide) (by decide)
example : lengthBits 1 5 = 3 := exactLength 1 5 2 (by decide) (by decide) (by decide)
example (k : Nat) : ¬ (info 0 7).atMost (bits k) := by
  rw [wholeBits]; simp

example : slots 4 4 [2,1,1] = 4 := by
  simp [slots, exactLength 2 4 0 (by decide) (by decide) (by decide),
    exactLength 1 4 1 (by decide) (by decide) (by decide)]
example : mixture [(1,2),(1,2)] 2 4 = info 4 8 := by decide
example : (info 1 2).plus (info 2 4) = info 2 8 := by decide

-- Four observations, empirical probabilities (3/4,1/4), uniform model.
example : entropy [(3,2),(1,2)] = ⟨256,27⟩ := by decide
example : crossEntropy [(3,2),(1,2)] 4 = ⟨256,16⟩ := by decide
example : divergence [(3,2),(1,2)] 4 = ⟨6912,4096⟩ := by decide
example : (entropy [(3,2),(1,2)]).atMost (crossEntropy [(3,2),(1,2)] 4) :=
  gibbs _ _ (by decide) (by decide)
example : predicted [(0,0),(2,1)] = 1 ∧ predicted [(1,0)] = 0 := by decide

-- Fourfold likelihood improvement can pay exactly two bits.
example (k : Nat) :
    ((crossEntropy [(2,2)] 2).plus (bits k)).atMost (crossEntropy [(2,1)] 2) ↔
    k ≤ 2 := by
  rw [pays _ _ _ _ (by decide) (by decide)]
  change 2^k * 1 ≤ 4 ↔ _
  rw [Nat.mul_one, ← Nat.le_log2 (by decide : 4 ≠ 0)]
  have lo := (Nat.le_log2 (by decide : 4 ≠ 0) (k := 2)).mpr (by decide)
  have hi := (Nat.log2_lt (by decide : 4 ≠ 0) (k := 3)).mpr (by decide)
  omega

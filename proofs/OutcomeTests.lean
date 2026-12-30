import proofs.Outcome
open MinArc.Outcome
private theorem value {n k : Nat} (nz : n ≠ 0) (a : 2^k ≤ n) (b : n < 2^(k+1)) :
    n.log2 = k := by
  have := (Nat.le_log2 nz).mpr a
  have := (Nat.log2_lt nz).mpr b
  omega
example : header 3141622 false = 121 := by decide +kernel
example : header 3141622 true = 122 := by decide +kernel
example : header 32768 true = 27 := by decide +kernel
example : header 32769 true = 28 := by decide +kernel
example : precision 0 = 12 := by
  unfold precision
  rw [value (n := 0+1) (k := 0) (by decide) (by decide) (by decide)]
  decide +kernel
example : precision 65535 = 20 := by
  unfold precision
  rw [value (n := 65535+1) (k := 16) (by decide) (by decide) (by decide)]
  decide +kernel
example : limit 1 100 = 262144 := by decide +kernel
example : limit 1 1 = 4096 := by decide +kernel
example : fraction 65536 = 8 := by
  unfold fraction
  rw [value (n := 65536) (k := 16) (by decide) (by decide) (by decide)]
  decide +kernel
example : gapBits 64 10 20 = 3 := by decide +kernel
example : gapBits 64 10 21 = 2 := by decide +kernel
example : packed 3141622 false 632819 = 633171 := by decide +kernel
example : packed 3141622 true 623360 = 623713 := by decide +kernel
example : stage 4090 40960 = 4096 := by decide +kernel
example : stage (-50) 8192 = -52 := by decide +kernel
example : guided ⟨0,4096,8192⟩ 20 = 23 := by decide +kernel
example : learnError 0 1 32768 1 = 2048 := by decide +kernel
example : ocm4 ⟨4096,fun _ => 0⟩ 123 (fun _ => 0) 0 0 none = 123 := by decide +kernel
example : adaptive5 4000 104857600 = 4096 := by decide +kernel
example : mixerUpdate 65536 0 64 1 = 1 := by
  unfold mixerUpdate fraction
  rw [value (n := 65536) (k := 16) (by decide) (by decide) (by decide)]
  decide +kernel
example : rescale 131072 131072 = (65536,65536) := by decide +kernel
example : gapBucket 32 64 8 9 = 24 := by
  unfold gapBucket
  rw [value (n := 32) (k := 5) (by decide) (by decide) (by decide)]
  decide +kernel
example : packed 1 true 99 = packed 1 false 100 := by decide +kernel
example : actions 0 1 2 3 = 27 := by decide
example : (learnGuide ⟨0,0,0⟩ 3 0 1024).phase = 128 := by decide
example : probability 0 16 = 536870912 := by decide +kernel

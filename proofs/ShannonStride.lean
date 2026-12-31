import Init

namespace Shannon.Stride

-- Multiply likelihoods before rounding. This permits losses within a rule.
def score (p z o : Nat) := (65535-2*p)^z * (2*p+1)^o

def bound (a b : Nat) := ((b-1)/a).log2

theorem threshold (a b k : Nat) (ha : 0 < a) (hk : 0 < k) :
    k ≤ bound a b ↔ 2^k * a < b := by
  unfold bound
  have hp := Nat.mul_le_mul_right a (show 1 ≤ 2^k from Nat.pow_pos (by decide))
  simp only [Nat.one_mul] at hp
  by_cases h : (b-1)/a = 0
  · have u := (Nat.div_lt_iff_lt_mul ha).mp (show (b-1)/a < 1 by omega)
    rw [h, Nat.log2_zero]
    omega
  · rw [Nat.le_log2 h, Nat.le_div_iff_mul_le ha]
    omega

-- Different repetitions cover disjoint bins in strictly increasing order.
theorem separated (base stride width i j x y : Nat)
    (gap : width < stride) (hi : i < j) (hx : x < width) :
    base+i*stride+x+1 < base+j*stride+y := by
  have h := Nat.mul_le_mul_right stride (show i+1 ≤ j by omega)
  rw [Nat.succ_mul] at h
  omega

def products : List Nat → Option (Nat × Nat)
  | [] => some (1,1)
  | p::q::z::o::xs => do
    guard (p < 16384 && q < 16384)
    let (a,b) ← products xs
    return (score p z o * a, score q z o * b)
  | _ => none

end Shannon.Stride

def main : IO Unit := do
  let stream ← IO.getStdin
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    let some row := (line.trim.splitOn " ").mapM String.toNat?
      | throw (IO.userError "invalid counts")
    let some (a,b) := Shannon.Stride.products row
      | throw (IO.userError "invalid grid")
    IO.println (Shannon.Stride.bound a b)

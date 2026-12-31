import Shannon

namespace Shannon.Discovery

-- Each decision uses mass (2p+1)/65536, as in the x86 reader.
def events (zeros ones p : Nat) : Table :=
  [(zeros, 65535-2*p), (ones, 2*p+1)]

def likelihood (z o p : Nat) := predicted (events z o p)

def improves (z o p q charge : Nat) : Bool :=
  decide (2^charge * likelihood z o p < likelihood z o q)

theorem strictGain (z o p q charge : Nat) (h : improves z o p q charge = true) :
    ((crossEntropy (events z o q) 65536).plus (bits charge)).atMost
      (crossEntropy (events z o p) 65536) := by
  rw [pays (events z o p) (events z o q) 65536 charge (by decide) rfl]
  exact Nat.le_of_lt (of_decide_eq_true h)

-- Two grid points bracketing the empirical Bernoulli optimum, clipped
-- at both ends. Retain p on ties, then prefer the lower grid point.
def candidates (z o : Nat) : Nat × Nat :=
  let n := z+o
  let lo := min 32767 ((65536*o-n)/(2*n))
  (lo, min 32767 (lo+1))

def choose (z o p : Nat) : Nat :=
  let (a,b) := candidates z o
  let q := if improves z o a b 0 then b else a
  if improves z o p q 0 then q else p

theorem optimalPair (z o p : Nat) :
    let q := choose z o p
    likelihood z o p ≤ likelihood z o q ∧
    likelihood z o (candidates z o).1 ≤ likelihood z o q ∧
    likelihood z o (candidates z o).2 ≤ likelihood z o q := by
  simp only [choose, improves, Nat.pow_zero, Nat.one_mul, decide_eq_true_eq]
  split <;> split <;> omega

-- For every strictly positive charge the reported threshold is exact,
-- including ties. Zero serves as the sentinel for sub-bit savings.
theorem threshold (old new k : Nat) (ho : 0 < old) (hk : 0 < k) :
    k ≤ ((new-1)/old).log2 ↔ 2^k * old < new := by
  have hp := Nat.mul_le_mul_right old (show 1 ≤ 2^k from Nat.pow_pos (by decide))
  simp only [Nat.one_mul] at hp
  by_cases h : (new-1)/old = 0
  · have b := (Nat.div_lt_iff_lt_mul ho).mp (show (new-1)/old < 1 by omega)
    rw [h, Nat.log2_zero]
    omega
  · rw [Nat.le_log2 h, Nat.le_div_iff_mul_le ho]
    omega

-- A floor on strict bit savings. The threshold test uses the actual
-- integers even at an exact power of two.
def report (z o p : Nat) : String :=
  let q := choose z o p
  let old := likelihood z o p
  let new := likelihood z o q
  let gain := ((new-1)/old).log2
  s!"{p} {q} {gain}"

end Shannon.Discovery

def main : IO Unit := do
  let stream ← IO.getStdin
  let mut p := 0
  repeat
    let line ← stream.getLine
    if line.isEmpty then break
    match (line.trim.splitOn " ").map String.toNat? with
    | [some z, some o] =>
      if p >= 16384 then throw (IO.userError "too many folded forecasts")
      IO.println (Shannon.Discovery.report z o p)
      p := p+1
    | _ => throw (IO.userError "expected two counts")

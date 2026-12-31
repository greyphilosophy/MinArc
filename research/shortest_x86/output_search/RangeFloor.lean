import Init

namespace RangeFloor

-- Width is inclusive. The top-byte loop has finished before a decision,
-- so distinct endpoint bytes imply width at least two.
def branch (w p : Nat) (one : Bool) :=
  let cut := (w-1)/4096 * (4096-p) + 1
  if one then w - cut else cut

theorem contraction (w p : Nat) (one : Bool) (hw : 2 ≤ w)
    (low : 1 ≤ p) (high : p ≤ 4095) :
    4097 * branch w p one ≤ 4096 * w := by
  have a := Nat.mul_le_mul_left ((w-1)/4096) (show 1 ≤ 4096-p by omega)
  have b := Nat.mul_le_mul_left ((w-1)/4096) (show 4096-p ≤ 4095 by omega)
  simp only [branch]
  split <;> omega

theorem refill (lo hi : Nat) (h : lo ≤ hi) :
    (256*hi+255 - 256*lo + 1) = (hi-lo+1)*256 := by omega

-- Arbitrary probabilities and refill counts, including multiple bytes
-- after a decision. This relaxes the native reader's transition rules.
inductive Run : Nat → Nat → Nat → Prop where
  | done (w : Nat) (positive : 1 ≤ w) : Run w 0 0
  | step {w p k n r : Nat} {one : Bool} (hw : 2 ≤ w)
      (low : 1 ≤ p) (high : p ≤ 4095)
      (rest : Run (branch w p one * 256^k) n r) : Run w (n+1) (r+k)

theorem budget {w n r : Nat} (run : Run w n r) :
    4097^n ≤ 4096^n * w * 256^r := by
  induction run with
  | done w hw => simpa using hw
  | @step w p k n r one hw low high rest ih =>
    rw [Nat.pow_succ, Nat.pow_succ, Nat.pow_add]
    apply Nat.le_trans (Nat.mul_le_mul_right 4097 ih)
    have h := Nat.mul_le_mul_left (4096^n * 256^k * 256^r) (contraction w p one hw low high)
    simpa only [Nat.mul_assoc, Nat.mul_comm, Nat.mul_left_comm] using h

set_option exponentiation.threshold 3000
theorem block : 2 * 4096 ^ 2840 ≤ 4097 ^ 2840 := by decide

theorem packet {n r : Nat} (run : Run (2^32) n r) :
    n / 2840 ≤ 8 * (4+r) := by
  let q := n / 2840
  let t := n % 2840
  have eq : n = 2840*q + t := by unfold q t; omega
  have h : 2^q * 4096^n ≤ 4097^n := by
    have b := Nat.mul_le_mul (Nat.pow_le_pow_left block q)
      (Nat.pow_le_pow_left (show 4096 ≤ 4097 by decide) t)
    rw [eq, Nat.pow_add, Nat.pow_add, Nat.pow_mul, Nat.pow_mul]
    rw [Nat.mul_pow, Nat.mul_assoc] at b
    exact b
  have a := Nat.le_trans h (budget run)
  rw [Nat.mul_comm (2^q), Nat.mul_assoc] at a
  have c := Nat.le_of_mul_le_mul_left a (Nat.pow_pos (by decide))
  apply (Nat.pow_le_pow_iff_right (show 1 < 2 by decide)).mp
  rw [Nat.mul_add, Nat.pow_add, Nat.pow_mul 2 8 r]
  exact c

theorem calgary {r : Nat} (run : Run (2^32) (8*3141622) r) :
    1107 ≤ 4+r := by
  have h := packet run
  omega

end RangeFloor

namespace RangeFloor

-- The probability and observed bit determine interval evolution. The code
-- register selects a bit but cannot change the number of reads for that bit.
structure Interval where
  lo : Nat
  hi : Nat

abbrev Event := Nat × Bool

def splitAtBit (i : Interval) (e : Event) : Interval :=
  let mid := i.lo + (i.hi - i.lo)/4096 * (4096-e.1)
  if e.2 then ⟨mid+1, i.hi⟩ else ⟨i.lo, mid⟩

-- A nonempty 32-bit interval needs at most four equal-byte shifts.
def normalize : Nat → Interval → Nat × Interval
  | 0, i => (0,i)
  | fuel+1, i =>
    if i.lo / 16777216 = i.hi / 16777216 then
      let next := normalize fuel
        ⟨i.lo % 16777216 * 256, i.hi % 16777216 * 256 + 255⟩
      (next.1+1,next.2)
    else (0,i)

def reads : List Event → Interval → Nat
  | [], _ => 0
  | e :: es, i =>
    let next := normalize 4 (splitAtBit i e)
    next.1 + reads es next.2

inductive Fits : List Event → Interval → Nat → Prop where
  | done (i : Interval) (unused : Nat) : Fits [] i unused
  | step {i : Interval} {e : Event} {es : List Event} {remaining : Nat}
      (rest : Fits es (normalize 4 (splitAtBit i e)).2 remaining) :
      Fits (e::es) i ((normalize 4 (splitAtBit i e)).1 + remaining)

theorem necessary {es i n} (h : Fits es i n) : reads es i ≤ n := by
  induction h with
  | done => exact Nat.zero_le _
  | step _ ih => exact Nat.add_le_add_left ih _

-- The trace replay supplies the read count externally. The 232 header
-- bytes are disjoint from the packet for the predict.ld layout.
theorem traceFloor {es n fileBytes}
    (replay : reads es ⟨0,4294967295⟩ = 695678)
    (fits : Fits es ⟨0,4294967295⟩ n)
    (layout : 232 + 4 + n ≤ fileBytes) : 695914 ≤ fileBytes := by
  have h := necessary fits
  omega

end RangeFloor

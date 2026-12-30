import Std

namespace MinArc.Causal

-- Confidence threshold tests feed two eight-bit histories.
def event (loss threshold : Nat) := if threshold < loss then 1 else 0
def push (h e : Nat) := (2*h+e)%256

theorem nestedFailures (loss : Nat) :
    event loss 1819 ≤ event loss 847 ∧
    ∀ h threshold, push h (event loss threshold) < 256 := by
  unfold event push
  constructor
  · split <;> split <;> omega
  · intro h threshold; omega

-- A local forecast can feed another learned mixer without sending a selector.
variable {State Bit : Type}
def cascade (first : State → List Int) (second : State → List Int → Int)
    (s : State) := second s (first s)

def replay (learn : State → Bit → State) (predict : State → Int) (s : State) :
    List Bit → List Int
  | [] => []
  | b::bs => predict s :: replay learn predict (learn s b) bs

-- A learned second stage depends only on the observed prefix.
theorem causalPrefix (first : State → List Int) (second : State → List Int → Int)
    (learn : State → Bit → State) (s : State) (xs ys : List Bit) :
    (replay learn (cascade first second) s (xs ++ ys)).take xs.length =
      replay learn (cascade first second) s xs := by
  induction xs generalizing s with
  | nil => simp [replay]
  | cons b bs ih => simp [replay,ih]

-- For a transition with flow f into a node with observations a,b,
-- move a rounded-down share of each count to its clone.
def share (n f total : Nat) := n*f/total

theorem cloneMass (a b f : Nat) (h : f ≤ a+b) :
    let x := share a f (a+b)
    let y := share b f (a+b)
    (a-x)+x = a ∧ (b-y)+y = b := by
  have bound (n : Nat) : share n f (a+b) ≤ n := by
    by_cases hz : a+b = 0
    · simp [share,hz]
    have h1 := Nat.mul_le_mul_left n h
    have h2 := Nat.mul_lt_mul_of_pos_right (Nat.lt_succ_self n) (show 0 < a+b by omega)
    exact Nat.lt_succ_iff.mp ((Nat.div_lt_iff_lt_mul (by omega)).mpr (by omega))
  exact ⟨Nat.sub_add_cancel (bound a), Nat.sub_add_cancel (bound b)⟩

-- A stride learned from past occurrences may only read complete preceding rows.
theorem previousRows (pos stride : Nat) (p : stride > 0) (enough : 2*stride ≤ pos) :
    pos-2*stride < pos-stride ∧ pos-stride < pos := by omega

-- A space in the main stream consumes one side bit. Other bytes consume none.
def separate : List Nat → List Nat × List Bool
  | [] => ([],[])
  | x::xs =>
    let (main,side) := separate xs
    if x = 10 ∨ x = 32 then (32::main, decide (x=10)::side)
    else (x::main,side)

def join : List Nat → List Bool → Option (List Nat)
  | [], [] => some []
  | [], _::_ => none
  | x::xs, side =>
    if x = 32 then
      match side with
      | [] => none
      | b::bs => (join xs bs).map ((if b then 10 else 32) :: ·)
    else (join xs side).map (x :: ·)

theorem lossless (xs : List Nat) : join (separate xs).1 (separate xs).2 = some xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    by_cases a : x = 10
    · subst x; simp [separate,join,ih]
    by_cases b : x = 32
    · subst x; simp [separate,join,ih]
    simp [separate,join,a,b,ih]

-- The primary stream preserves byte length, so the old inverse program
-- still addresses the same regions after reconstruction.
theorem sameLength (xs : List Nat) : (separate xs).1.length = xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    by_cases h : x = 10 ∨ x = 32 <;> simp [separate,h,ih]

-- The count pair uses add-one smoothing. After halving on reaching
-- 32768 the integer arithmetic split remains strictly interior.
theorem sideProbability (a b : Nat) (ha : a < 32768) (hb : b < 32768) :
    let p := ((a+1)*65536)/(2+a+b)
    0 < p ∧ p < 65536 := by
  have pos : 0 < 2+a+b := by omega
  constructor
  · apply Nat.div_pos <;> omega
  · exact (Nat.div_lt_iff_lt_mul pos).mpr (by omega)

theorem payForSide (oldMain newMain side oldReader newReader : Nat)
    (h : oldReader ≤ newReader) :
    newMain + side + newReader < oldMain + oldReader ↔
      side + (newReader-oldReader) < oldMain-newMain := by omega

example : join [32] [] = none := by decide
example : join [] [true] = none := by decide
example : join [32,32,0] [true,false] = some [10,32,0] := by decide

end MinArc.Causal

import Std.Tactic.BVDecide

namespace Replay

variable {State Input Result : Type}

-- Buffers preserve every transition, including the final partial block.
theorem buffered (step : State → Input → State) (s : State) (blocks : List (List Input)) :
    blocks.foldl (fun a block => block.foldl step a) s =
    blocks.flatten.foldl step s := by
  induction blocks generalizing s with
  | nil => rfl
  | cons b bs ih => simp [List.foldl_append, ih]

-- A saved pilot includes the entire coder state and the unfinished prefix.
theorem resume (step : State → Input → State) (s saved : State) (a b : List Input)
    (h : saved = a.foldl step s) :
    b.foldl step saved = (a ++ b).foldl step s := by
  rw [List.foldl_append, h]

-- The same checked trace/stream key gives the same reader decision.
theorem share (read : Input → Result) (x y : Input) (same : x = y)
    (cached : Result) (ok : cached = read x) : cached = read y := by
  rw [ok, same]

-- Dropping the control encoder is valid when the expert cannot observe it.
theorem project (step : State → Input → State) (control : Result → State → Input → Result)
    (s : State) (r : Result) (xs : List Input) :
    (xs.foldl (fun a x => (step a.1 x, control a.2 a.1 x)) (s,r)).1 =
    xs.foldl step s := by
  induction xs generalizing s r with
  | nil => rfl
  | cons x xs ih => exact ih _ _

-- Equal initial totals and one visit per bit preserve synchronization.
theorem totals (update : Nat → Nat) (n t : Nat) :
    (List.replicate n t).map update = List.replicate n (update t) := by simp

-- Split off the low lane. Apply recursively to the remaining price lanes.
theorem lane (a b x y : Nat) (safe : a + b < 4294967296) :
    let z := (a + 4294967296*x) + (b + 4294967296*y)
    z % 4294967296 = a+b ∧ z / 4294967296 = x+y := by
  dsimp
  omega

theorem masks (a b m n : BitVec 8) :
    ((a ++ b) &&& (m ++ n)) = ((a &&& m) ++ (b &&& n)) := by bv_decide
end Replay

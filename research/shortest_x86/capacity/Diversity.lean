import Std

namespace MinArc.Diversity

-- Match the four low index bits of the x86 expert. Rates are in
-- sixty-fourths, recurrent retention in eighths and loss weights in halves.
def flag (n bit : Nat) := n / bit % 2 == 1

def rate (mask j center : Nat) :=
  if flag mask 1 then (if flag j 1 then center+1 else center-1) else center

def retention (mask j : Nat) :=
  if flag mask 2 then (if flag j 2 then 7 else 5) else 6

def history (mask j h : Nat) :=
  if flag mask 4 && flag j 4 then h % 16777216 else h

def weight (mask j : Nat) (lower : Bool) :=
  if flag mask 8 then (if flag j 8 == lower then 3 else 1) else 2

def rates := [6,5,7,8]
def masks := List.range 16
def experts := List.range 32
def grid := masks.flatMap fun m => rates.map fun r => [m,32,27,r]

theorem factorial : grid.length = 64 ∧ grid.Nodup := by decide

-- Every four-bit pattern has two representatives. The expert-specific
-- seed still differs, so identical settings need not give identical states.
theorem replicated : masks.all (fun m =>
    (experts.filter (fun j => j % 16 == m)).length == 2) = true := by decide

theorem context (m j h : Nat) :
    history m j h = h ∨ history m j h < 16777216 := by
  unfold history
  split
  · exact Or.inr (Nat.mod_lt _ (by decide))
  · exact Or.inl rfl

set_option maxHeartbeats 4000000
set_option maxRecDepth 4096

-- These are coefficient budgets, not a guarantee of equal gradient norms.
theorem balanced : masks.all (fun m =>
    (experts.map (retention m)).sum == 32*6 &&
    (rates.all fun r => (experts.map fun j => rate m j r).sum == 32*r) &&
    ([true,false].all fun y =>
      (experts.map fun j => weight m j y).sum == 32*2 &&
      (rates.all fun r =>
        (experts.map fun j => weight m j y * rate m j r).sum == 32*2*r))) = true := by decide

-- Negative joint price change is possible despite two individually
-- losing edits. Never use either singleton as a lower bound on both.
theorem interaction (base a b both : Int) :
    both < base ↔ both-a-b+base < -((a-base)+(b-base)) := by omega

end MinArc.Diversity

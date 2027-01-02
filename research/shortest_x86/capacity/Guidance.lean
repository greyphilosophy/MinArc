import Std

namespace MinArc.Guidance

def grid := [32,27,0,0] :: ((List.range 6).flatMap fun r =>
  [1,2,3].map fun t => [32,27,r+1,t]) ++ (List.range 6).map (fun r => [32,27,r+1,4]) ++ [1,2,3,4].map (fun t => [32,27,7,t])

theorem coverage : grid.Nodup ∧ grid.length = 29 := by decide

-- After retirement both learners execute the same continuation.
variable {S : Type}
def cost (step : S → Bool → S) (loss : S → Bool → Int) (s : S) : List Bool → Int
  | [] => 0
  | y::ys => loss s y + cost step loss (step s y) ys

theorem noCarry (step : S → Bool → S) (loss : S → Bool → Int)
    (a b : S) (h : a = b) (tail : List Bool) :
    cost step loss a tail - cost step loss b tail = 0 := by simp [h]

-- All terms in identical units. Rounding and arithmetic termination
-- belong in overhead if using ideal information costs.
theorem profitable (early late guidedEarly guidedLate overhead extra : Int) :
    guidedEarly + guidedLate + extra < early + late + overhead ↔
    extra - overhead < (early-guidedEarly)+(late-guidedLate) := by omega

theorem coupling (a b : Int) :
    (7*a+b)+(7*b+a) = 8*(a+b) := by omega

end MinArc.Guidance

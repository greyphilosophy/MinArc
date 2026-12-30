import Std

namespace PredDiscovery

-- Reflect forecasts into a prediction of the rare (error) event.
def mirror (p : Nat) (guess : Bool) : Nat := if guess then 4095 - p else p

theorem restore (p : Nat) (guess : Bool) (h : p ≤ 4095) :
    mirror (mirror p guess) guess = p := by
  cases guess <;> simp [mirror] <;> omega

theorem polarity (p : Nat) (h : p ≤ 4095) :
    mirror p (decide (2048 ≤ p)) < 2048 := by
  unfold mirror
  split <;> simp_all <;> omega

theorem adjust (low bias step : Nat) (h : low < 2048)
    (small : bias ≤ 2) (sh : 1 ≤ step) :
    low + bias + low / 2^step ≤ 4095 := by
  have d : 2 ≤ 2^step := by
    have t : 2^1 ≤ 2^step := Nat.pow_le_pow_right (by decide) sh
    exact t
  have m := Nat.div_le_div_left d (by decide : 0 < 2)
    (a := low)
  omega

def weight (p y : Nat) := if y=1 then 2*p+1 else 8191-2*p

theorem preserve (p y : Nat) (b : Bool) (hy : y ≤ 1) (hp : p ≤ 4095) :
    weight (mirror p b) (if b then 1-y else y) = weight p y := by
  cases b <;> simp [mirror,weight] <;> split <;> split <;> omega

def state (p : Nat) (err : Bool) := p + if err then 2048 else 0

theorem unpack (p : Nat) (err : Bool) (h : p < 2048) :
    state p err % 2048 = p ∧ (state p err ≥ 2048 ↔ err) := by
  cases err <;> simp [state] <;> omega

end PredDiscovery

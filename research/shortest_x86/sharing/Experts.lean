import Init

namespace CausalExperts

-- The flag is computed from the current PPM forecast, before learning.
def route (history : Nat) (strong : Bool) :=
  history % 4 + if strong then 4 else 0

theorem confidence_partition (h : Nat) (s : Bool) :
    route h s < 8 ∧ (route h s ≥ 4 ↔ s = true) := by
  cases s <;> simp [route] <;> omega

structure Words where
  token : Nat
  last : Nat

def advance (w : Words) (complete letter : Bool) (c : Nat) : Words :=
  if !complete then w
  else if letter then ⟨(33*w.token+c) % 2^32, w.last⟩
  else if w.token = 0 then w else ⟨0, w.token⟩

theorem word_boundary (w : Words) (c : Nat) (h : w.token ≠ 0) :
    advance w true false c = ⟨0, w.token⟩ ∧
    (advance w true true c).last = w.last ∧
    advance w false true c = w := by simp [advance, h]

def wordRow (w : Words) (pre : Nat) :=
  24576 + ((257*w.last+pre) % 2^32) % 8192

theorem reserved (w : Words) (p : Nat) :
    24576 ≤ wordRow w p ∧ wordRow w p < 32768 := by
  unfold wordRow
  omega

def capacity (h : Nat) := if h % 8 = 0 then 12 else 16

theorem active_rows (h i : Nat) (hi : i < capacity h) :
    i < 16 ∧ (12 ≤ i → h % 8 ≠ 0) := by
  unfold capacity at hi
  split at hi <;> omega

def transfer (file pre : Nat) := 4096 + pre*2 + if file ≥ 10 then 1 else 0

theorem shared_iff (a b p : Nat) (hp : p < 256) :
    transfer a p < 4608 ∧ (transfer a p = transfer b p ↔ (a ≥ 10 ↔ b ≥ 10)) := by
  unfold transfer
  split <;> split <;> omega

-- A layout changes addressing, preserving the selected logical parameter.
def columns (w : Nat → Nat → Int) (j i : Nat) := w i j
theorem same_score (w : Nat → Nat → Int) (row : Nat) (inputs : List Nat) :
    (inputs.map (fun j => columns w j row)).sum =
    (inputs.map (w row)).sum := rfl

def cost (p : Nat × Nat) := 1080 + 37781 + 4573 + 18249 + p.1 + p.2

theorem joint_gain (a b : Nat × Nat) :
    cost a < cost b ↔ a.1 + a.2 < b.1 + b.2 := by
  unfold cost
  omega

end CausalExperts

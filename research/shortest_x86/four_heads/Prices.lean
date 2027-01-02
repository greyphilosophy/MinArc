import Std

namespace MinArc.FourHeadPrices
def measured : List (Nat × Nat) := [
  (493023, 14781),
  (493023, 14783),
  (493023, 14797),
  (493023, 14793),
  (493532, 14986),
  (493532, 14988),
  (493532, 14986),
  (493532, 14986),
  (493560, 14951),
  (493560, 14953),
  (493560, 14971),
  (493560, 14971)]

-- Arithmetic, packed reader (including first 4800 GEO bytes), and fixed tail.
def cost (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
def prices := measured.map cost

theorem checked : prices.length = 12 ∧ 569173 ∈ prices ∧
    prices.all (fun n => decide (569173 ≤ n)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : 569173 ≤ cost x := by
  have h : cost x ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp checked.2.2 _ h)

theorem strictGain (main packed : Nat) :
    cost (main,packed) < 569173 ↔ main + packed ≤ 507803 := by
  simp only [cost]
  omega
end MinArc.FourHeadPrices

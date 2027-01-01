import Std

namespace Successors

def prices : List (Nat × Nat) := [(493831, 14432), (493831, 14447), (493918, 14567), (493918, 14562), (493867, 14565), (493867, 14566), (493980, 14570), (493980, 14556), (494053, 14553), (494053, 14541), (493954, 14679), (493954, 14674), (493944, 14611), (493944, 14599), (494181, 14581), (494181, 14593), (494171, 14705), (494171, 14726), (493915, 14556), (493915, 14550), (493911, 14557), (493911, 14551), (493882, 14583), (493882, 14588), (493878, 14719), (493878, 14720), (493826, 14574), (493826, 14584)]
def size (x : Nat × Nat) := x.1 + x.2 + 42267 + 19102
theorem checked : prices.length = 28 ∧ 569632 ∈ prices.map size ∧
    prices.all (fun x => decide (569632 ≤ size x)) = true := by decide +kernel
theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : 569632 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp checked.2.2 x hx)

end Successors

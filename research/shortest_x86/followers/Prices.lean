import Followers

namespace Followers

def costs : List (Nat × Nat) := [(495559, 13270), (495559, 13280), (495399, 13628), (495399, 13644), (494900, 13938), (494900, 13932), (493878, 14742), (493878, 14738), (494089, 14430), (494089, 14447), (494039, 14453), (494039, 14444), (494093, 14732), (494093, 14746), (493809, 14775), (493809, 14781), (494010, 14446), (494010, 14447), (493831, 14432), (493831, 14447)]

def size (x : Nat × Nat) :=
  x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : costs.length = 20 ∧
    569632 ∈ costs.map size ∧
    costs.all (fun x => decide (569632 ≤ size x)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ costs) : 569632 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x hx)

end Followers

import Sil

namespace Sil

def costs : List (Nat × Nat) := [(493831, 14432), (493831, 14447), (493769, 14504), (493769, 14515), (493907, 14478), (493907, 14474), (493831, 14548), (493831, 14539), (493825, 14567), (493825, 14578), (493830, 14560), (493830, 14563), (493842, 14879), (493842, 14881)]

def size (x : Nat × Nat) :=
  x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : costs.length = 14 ∧
    569632 ∈ costs.map size ∧
    costs.all (fun x => decide (569632 ≤ size x)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ costs) : 569632 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x hx)

end Sil

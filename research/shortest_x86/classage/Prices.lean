import ClassAge

namespace ClassAge

def costs : List (Nat × Nat) := [(493761, 14449), (493761, 14462), (493696, 14555), (493696, 14564), (493793, 14479), (493793, 14492), (493745, 14495), (493745, 14487), (493696, 14558), (493696, 14567), (493696, 14558), (493696, 14549), (493745, 14503), (493745, 14489), (493745, 14495), (493745, 14487)]

def size (x : Nat × Nat) :=
  x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : costs.length = 16 ∧
    569579 ∈ costs.map size ∧
    costs.all (fun x => decide (569579 ≤ size x)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ costs) : 569579 ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x hx)

end ClassAge

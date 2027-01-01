import Warm
namespace Warm
def charges : List ((Int × Bool × Nat) × Nat × Nat) := [
  ((0,true,0),493002,14771),
  ((0,true,87),493002,14768),
  ((0,false,0),493002,14788),
  ((0,false,87),493002,14784),
  ((2,true,0),492996,14889),
  ((2,true,87),492996,14892),
  ((2,false,0),492996,14896),
  ((2,false,87),492996,14892),
  ((1,true,0),493004,14885),
  ((1,true,87),493004,14880),
  ((1,false,0),493004,14892),
  ((1,false,87),493004,14888),
  ((-1,true,0),493000,14886),
  ((-1,true,87),493000,14882),
  ((-1,false,0),493000,14894),
  ((-1,false,87),493000,14890)]
def totals := charges.map fun x => Orbits.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[1]? = some 569139 ∧
    totals.all (fun n => decide (569139 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569139 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Warm

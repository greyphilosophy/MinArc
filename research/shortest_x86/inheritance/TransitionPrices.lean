import Transitions
namespace Transitions
def charges : List ((Plan × Bool × Nat) × Nat × Nat) := [
  ((.single_keep,true,0),493002,14771),
  ((.single_keep,true,87),493002,14768),
  ((.single_keep,false,0),493002,14788),
  ((.single_keep,false,87),493002,14784),
  ((.reset,true,0),492999,14792),
  ((.reset,true,87),492999,14790),
  ((.reset,false,0),492999,14813),
  ((.reset,false,87),492999,14805),
  ((.half,true,0),492995,14809),
  ((.half,true,87),492995,14807),
  ((.half,false,0),492995,14825),
  ((.half,false,87),492995,14823),
  ((.restore,true,0),492994,14785),
  ((.restore,true,87),492994,14785),
  ((.restore,false,0),492994,14808),
  ((.restore,false,87),492994,14809),
  ((.mixed,true,0),492996,14855),
  ((.mixed,true,87),492996,14849),
  ((.mixed,false,0),492996,14854),
  ((.mixed,false,87),492996,14849)]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 20 := by decide
theorem attained : totals[1]? = some 569139 ∧
    totals.all (fun n => decide (569139 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569139 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Transitions

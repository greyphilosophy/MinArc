import OrbitGrid
namespace OrbitGrid
def charges : List ((Option (Int × Nat) × Bool × Nat) × Nat × Nat) := [
  ((none,true,0),493023,14781),
  ((none,true,87),493023,14783),
  ((none,false,0),493023,14797),
  ((none,false,87),493023,14793),
  ((some (1,3),true,0),493011,14805),
  ((some (1,3),true,87),493011,14804),
  ((some (1,3),false,0),493011,14830),
  ((some (1,3),false,87),493011,14828),
  ((some (1,6),true,0),493028,14816),
  ((some (1,6),true,87),493028,14811),
  ((some (1,6),false,0),493028,14835),
  ((some (1,6),false,87),493028,14826),
  ((some (-1,3),true,0),493004,14808),
  ((some (-1,3),true,87),493004,14807),
  ((some (-1,3),false,0),493004,14835),
  ((some (-1,3),false,87),493004,14832),
  ((some (-1,6),true,0),493020,14819),
  ((some (-1,6),true,87),493020,14814),
  ((some (-1,6),false,0),493020,14838),
  ((some (-1,6),false,87),493020,14829),
  ((some (2,3),true,0),492996,14806),
  ((some (2,3),true,87),492996,14804),
  ((some (2,3),false,0),492996,14834),
  ((some (2,3),false,87),492996,14831),
  ((some (2,6),true,0),493020,14818),
  ((some (2,6),true,87),493020,14813),
  ((some (2,6),false,0),493020,14839),
  ((some (2,6),false,87),493020,14830)]
theorem exhaustive : charges.map Prod.fst = keys := by decide
def totals := charges.map fun row => Orbits.price row.2.1 row.2.2
theorem attained : totals[21]? = some 569169 ∧
    totals.all (fun n => decide (569169 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569169 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end OrbitGrid

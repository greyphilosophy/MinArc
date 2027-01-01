import Inheritance
namespace Inheritance

def charges : List ((Bool × Policy × Bool × Nat) × Nat × Nat) := [
  ((false,.keep,true,0),493023,14781),
  ((false,.keep,true,87),493023,14783),
  ((false,.keep,false,0),493023,14797),
  ((false,.keep,false,87),493023,14793),
  ((false,.state,true,0),493039,14792),
  ((false,.state,true,87),493039,14791),
  ((false,.state,false,0),493039,14816),
  ((false,.state,false,87),493039,14812),
  ((false,.correction,true,0),493090,14806),
  ((false,.correction,true,87),493090,14804),
  ((false,.correction,false,0),493090,14823),
  ((false,.correction,false,87),493090,14819),
  ((false,.both,true,0),493106,14814),
  ((false,.both,true,87),493106,14809),
  ((false,.both,false,0),493106,14822),
  ((false,.both,false,87),493106,14818),
  ((true,.keep,true,0),493002,14771),
  ((true,.keep,true,87),493002,14768),
  ((true,.keep,false,0),493002,14788),
  ((true,.keep,false,87),493002,14784),
  ((true,.state,true,0),493019,14793),
  ((true,.state,true,87),493019,14791),
  ((true,.state,false,0),493019,14809),
  ((true,.state,false,87),493019,14806),
  ((true,.correction,true,0),493051,14809),
  ((true,.correction,true,87),493051,14805),
  ((true,.correction,false,0),493051,14814),
  ((true,.correction,false,87),493051,14808),
  ((true,.both,true,0),493067,14804),
  ((true,.both,true,87),493067,14801),
  ((true,.both,false,0),493067,14809),
  ((true,.both,false,87),493067,14802)]

def totals := charges.map fun x => price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 32 := by decide

theorem attained : totals[17]? = some 569139 ∧
    totals.all (fun n => decide (569139 ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ totals) : 569139 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)

end Inheritance

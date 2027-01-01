import Second
namespace Second
def charges : List ((Policy × Bool × Nat) × Nat × Nat) := [
  ((.shared,true,0),493002,14771),
  ((.shared,true,87),493002,14768),
  ((.shared,false,0),493002,14788),
  ((.shared,false,87),493002,14784),
  ((.isolated,true,0),493010,14816),
  ((.isolated,true,87),493010,14817),
  ((.isolated,false,0),493010,14835),
  ((.isolated,false,87),493010,14834),
  ((.near,true,0),493004,14818),
  ((.near,true,87),493004,14816),
  ((.near,false,0),493004,14835),
  ((.near,false,87),493004,14838),
  ((.far,true,0),493003,14816),
  ((.far,true,87),493003,14817),
  ((.far,false,0),493003,14836),
  ((.far,false,87),493003,14835)]
def totals := charges.map fun x => Orbits.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[1]? = some 569139 ∧
    totals.all (fun n => decide (569139 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569139 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Second

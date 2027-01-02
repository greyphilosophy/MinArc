import Selective
namespace Selective

def charges : List ((Policy × Bool × Nat) × Nat × Nat) := [
  ((.single_keep,true,0),493002,14771),
  ((.single_keep,true,87),493002,14768),
  ((.single_keep,false,0),493002,14788),
  ((.single_keep,false,87),493002,14784),
  ((.harm,true,0),493023,14805),
  ((.harm,true,87),493023,14802),
  ((.harm,false,0),493023,14826),
  ((.harm,false,87),493023,14820),
  ((.majority,true,0),493020,14845),
  ((.majority,true,87),493020,14843),
  ((.majority,false,0),493020,14872),
  ((.majority,false,87),493020,14868),
  ((.soft,true,0),493007,14839),
  ((.soft,true,87),493007,14836),
  ((.soft,false,0),493007,14822),
  ((.soft,false,87),493007,14822),
  ((.window,true,0),493088,14865),
  ((.window,true,87),493088,14864),
  ((.window,false,0),493088,14864),
  ((.window,false,87),493088,14862)]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 20 := by decide
theorem attained : totals[1]? = some 569139 ∧
    totals.all (fun n => decide (569139 ≤ n)) = true := by decide

theorem minimum (x : Nat) (inMenu : x ∈ totals) : 569139 ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 x inMenu)

end Selective

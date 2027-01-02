import WeightReuse
namespace WeightReuse

def charges : List ((Plan × Bool × Nat) × Nat × Nat) := [
  ((.base,true,0),492931,14818),
  ((.base,true,87),492931,14817),
  ((.base,false,0),492931,14835),
  ((.base,false,87),492931,14830),
  ((.single_keep,true,0),493002,14771),
  ((.single_keep,true,87),493002,14768),
  ((.single_keep,false,0),493002,14788),
  ((.single_keep,false,87),493002,14784),
  ((.restore,true,0),493002,14865),
  ((.restore,true,87),493002,14859),
  ((.restore,false,0),493002,14866),
  ((.restore,false,87),493002,14862),
  ((.blend,true,0),493002,14873),
  ((.blend,true,87),493002,14876),
  ((.blend,false,0),493002,14870),
  ((.blend,false,87),493002,14865),
  ((.wide_restore,true,0),492931,14958),
  ((.wide_restore,true,87),492931,14956),
  ((.wide_restore,false,0),492931,14942),
  ((.wide_restore,false,87),492931,14942),
  ((.wide_blend,true,0),492931,14953),
  ((.wide_blend,true,87),492931,14951),
  ((.wide_blend,false,0),492931,14961),
  ((.wide_blend,false,87),492931,14956)]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 24 := by decide
theorem attained : totals[1]? = some 569117 ∧
    totals.all (fun n => decide (569117 ≤ n)) = true := by decide

theorem minimum (x : Nat) (inMenu : x ∈ totals) : 569117 ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 x inMenu)

end WeightReuse

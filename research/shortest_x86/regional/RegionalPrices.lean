import Std
namespace RegionalPrices
inductive Mode where
  | base | gap | half | persistent | damped
  deriving DecidableEq
def keys := [Mode.base, .gap, .half, .persistent, .damped].flatMap fun m =>
  [true,false].flatMap fun c => [0,87].map fun k => (m,c,k)
def charges : List ((Mode × Bool × Nat) × Nat × Nat) := [
  ((.base,true,0),492931,14818),
  ((.base,true,87),492931,14817),
  ((.base,false,0),492931,14835),
  ((.base,false,87),492931,14830),
  ((.gap,true,0),493503,15010),
  ((.gap,true,87),493503,15007),
  ((.gap,false,0),493503,15010),
  ((.gap,false,87),493503,15009),
  ((.half,true,0),493290,15026),
  ((.half,true,87),493290,15020),
  ((.half,false,0),493290,15023),
  ((.half,false,87),493290,15022),
  ((.persistent,true,0),493076,15026),
  ((.persistent,true,87),493076,15023),
  ((.persistent,false,0),493076,15023),
  ((.persistent,false,87),493076,15019),
  ((.damped,true,0),492973,15030),
  ((.damped,true,87),492973,15026),
  ((.damped,false,0),492973,15023),
  ((.damped,false,87),492973,15015)]
def totals := charges.map fun x =>
  x.2.1 + x.2.2 + (42267 - 4800) + 4573 + 18249 + 1080
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 20 := by decide
theorem attained : totals[1]? = some 569117 ∧
    totals.all (fun n => decide (569117 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569117 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end RegionalPrices

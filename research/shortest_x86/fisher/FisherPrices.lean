import Std
namespace FisherPrices
inductive Mode where
  | base | apm | fisher | both
  deriving DecidableEq
def keys := [Mode.base, .apm, .fisher, .both].flatMap fun m =>
  [true,false].flatMap fun c => [0,87].map fun k => (m,c,k)
def charges : List ((Mode × Bool × Nat) × Nat × Nat) := [
  ((.base,true,0),492931,14818),
  ((.base,true,87),492931,14817),
  ((.base,false,0),492931,14835),
  ((.base,false,87),492931,14830),
  ((.apm,true,0),493424,15020),
  ((.apm,true,87),493424,15022),
  ((.apm,false,0),493424,15026),
  ((.apm,false,87),493424,15025),
  ((.fisher,true,0),492932,14886),
  ((.fisher,true,87),492932,14882),
  ((.fisher,false,0),492932,14916),
  ((.fisher,false,87),492932,14911),
  ((.both,true,0),493425,15104),
  ((.both,true,87),493425,15102),
  ((.both,false,0),493425,15121),
  ((.both,false,87),493425,15119)]
def totals := charges.map fun x =>
  x.2.1 + x.2.2 + (42267 - 4800) + 4573 + 18249 + 1080
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[1]? = some 569117 ∧
    totals.all (fun n => decide (569117 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569117 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end FisherPrices

import Std
namespace EvidencePrices
inductive Mode where
  | base | fixed | slow | fast
  deriving DecidableEq
def keys := [Mode.base, .fixed, .slow, .fast].flatMap fun m =>
  [true,false].flatMap fun c => [0,87].map fun k => (m,c,k)
def charges : List ((Mode × Bool × Nat) × Nat × Nat) := [
  ((.base,true,0),492931,14818),
  ((.base,true,87),492931,14817),
  ((.base,false,0),492931,14835),
  ((.base,false,87),492931,14830),
  ((.fixed,true,0),492931,14921),
  ((.fixed,true,87),492931,14922),
  ((.fixed,false,0),492931,14931),
  ((.fixed,false,87),492931,14930),
  ((.slow,true,0),492931,14979),
  ((.slow,true,87),492931,14975),
  ((.slow,false,0),492931,14976),
  ((.slow,false,87),492931,14974),
  ((.fast,true,0),492931,14979),
  ((.fast,true,87),492931,14975),
  ((.fast,false,0),492931,14976),
  ((.fast,false,87),492931,14974)]
def totals := charges.map fun x =>
  x.2.1 + x.2.2 + (42267 - 4800) + 4573 + 18249 + 1080
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[1]? = some 569117 ∧
    totals.all (fun n => decide (569117 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569117 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end EvidencePrices

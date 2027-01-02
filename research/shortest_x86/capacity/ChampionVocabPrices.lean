import Std
namespace ChampionVocabPrices
inductive Mode where
  | identity | steady8 | adaptive8 | adaptive16
  deriving DecidableEq
def keys := [Mode.identity, .steady8, .adaptive8, .adaptive16].flatMap fun m =>
  [true,false].flatMap fun c => [0,87].map fun k => (m,c,k)
def charges : List ((Mode × Bool × Nat) × Nat × Nat) := [
  ((.identity,true,0),492931,14818),
  ((.identity,true,87),492931,14817),
  ((.identity,false,0),492931,14835),
  ((.identity,false,87),492931,14830),
  ((.steady8,true,0),494299,14998),
  ((.steady8,true,87),494299,14995),
  ((.steady8,false,0),494299,15016),
  ((.steady8,false,87),494299,15012),
  ((.adaptive8,true,0),494067,15036),
  ((.adaptive8,true,87),494067,15035),
  ((.adaptive8,false,0),494067,15031),
  ((.adaptive8,false,87),494067,15026),
  ((.adaptive16,true,0),493101,15053),
  ((.adaptive16,true,87),493101,15050),
  ((.adaptive16,false,0),493101,15041),
  ((.adaptive16,false,87),493101,15033)]
def totals := charges.map fun x =>
  x.2.1 + x.2.2 + (42267 - 4800) + 4573 + 18249 + 1080
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[1]? = some 569117 ∧
    totals.all (fun n => decide (569117 ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : 569117 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end ChampionVocabPrices

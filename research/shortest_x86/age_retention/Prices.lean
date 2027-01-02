import Std
namespace MinArc.AgePrices
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000

inductive Mode where
  | base | recent | reuse | age | signed | learn | bonus | adapt | credit
  deriving DecidableEq
abbrev Key := Mode × Bool × Bool × Nat
def modes := [Mode.base, .recent, .reuse, .age, .signed, .learn, .bonus, .adapt, .credit]
def menu : List Key := modes.flatMap fun m =>
  [false,true].flatMap fun compact =>
    [true,false].flatMap fun cols => [0,87].map fun k => (m,compact,cols,k)
def rows : List (Key × Nat × Nat) := [
  ((.base,false,true,0),492931,14818),
  ((.base,false,true,87),492931,14817),
  ((.base,false,false,0),492931,14835),
  ((.base,false,false,87),492931,14830),
  ((.base,true,true,0),492931,14784),
  ((.base,true,true,87),492931,14784),
  ((.base,true,false,0),492931,14794),
  ((.base,true,false,87),492931,14793),
  ((.recent,false,true,0),493095,14819),
  ((.recent,false,true,87),493095,14812),
  ((.recent,false,false,0),493095,14827),
  ((.recent,false,false,87),493095,14823),
  ((.recent,true,true,0),493095,14807),
  ((.recent,true,true,87),493095,14800),
  ((.recent,true,false,0),493095,14808),
  ((.recent,true,false,87),493095,14802),
  ((.reuse,false,true,0),493020,14835),
  ((.reuse,false,true,87),493020,14831),
  ((.reuse,false,false,0),493020,14851),
  ((.reuse,false,false,87),493020,14848),
  ((.reuse,true,true,0),493020,14816),
  ((.reuse,true,true,87),493020,14812),
  ((.reuse,true,false,0),493020,14817),
  ((.reuse,true,false,87),493020,14812),
  ((.age,false,true,0),492908,14855),
  ((.age,false,true,87),492908,14853),
  ((.age,false,false,0),492908,14847),
  ((.age,false,false,87),492908,14842),
  ((.age,true,true,0),492908,14837),
  ((.age,true,true,87),492908,14832),
  ((.age,true,false,0),492908,14817),
  ((.age,true,false,87),492908,14814),
  ((.signed,false,true,0),492908,14855),
  ((.signed,false,true,87),492908,14854),
  ((.signed,false,false,0),492908,14849),
  ((.signed,false,false,87),492908,14845),
  ((.signed,true,true,0),492908,14802),
  ((.signed,true,true,87),492908,14802),
  ((.signed,true,false,0),492908,14819),
  ((.signed,true,false,87),492908,14816),
  ((.learn,false,true,0),493020,14805),
  ((.learn,false,true,87),493020,14802),
  ((.learn,false,false,0),493020,14829),
  ((.learn,false,false,87),493020,14821),
  ((.learn,true,true,0),493020,14802),
  ((.learn,true,true,87),493020,14797),
  ((.learn,true,false,0),493020,14808),
  ((.learn,true,false,87),493020,14803),
  ((.bonus,false,true,0),493162,14857),
  ((.bonus,false,true,87),493162,14853),
  ((.bonus,false,false,0),493162,14868),
  ((.bonus,false,false,87),493162,14864),
  ((.bonus,true,true,0),493162,14826),
  ((.bonus,true,true,87),493162,14824),
  ((.bonus,true,false,0),493162,14840),
  ((.bonus,true,false,87),493162,14839),
  ((.adapt,false,true,0),492953,14847),
  ((.adapt,false,true,87),492953,14844),
  ((.adapt,false,false,0),492953,14839),
  ((.adapt,false,false,87),492953,14838),
  ((.adapt,true,true,0),492953,14824),
  ((.adapt,true,true,87),492953,14819),
  ((.adapt,true,false,0),492953,14809),
  ((.adapt,true,false,87),492953,14806),
  ((.credit,false,true,0),493163,14847),
  ((.credit,false,true,87),493163,14847),
  ((.credit,false,false,0),493163,14838),
  ((.credit,false,false,87),493163,14835),
  ((.credit,true,true,0),493163,14825),
  ((.credit,true,true,87),493163,14820),
  ((.credit,true,false,0),493163,14833),
  ((.credit,true,false,87),493163,14834)]
def prices := rows.map fun r => r.2.1 + r.2.2 + (42267-4800) + 4573 + 18249 + 1080

theorem coverage : rows.map Prod.fst = menu ∧ menu.length = 72 ∧
    modes.Nodup := by decide

theorem winners : (rows.zip prices).filter (fun x => decide (x.2 ≤ 569079)) =
    [(((.signed,true,true,0),492908,14802),569079),
     (((.signed,true,true,87),492908,14802),569079)] := by decide

theorem attained : prices[36]? = some 569079 ∧
    prices.all (fun n => decide (569079 ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ prices) : 569079 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)

-- The four builds at each offset vary orientation and prefix key.
def best (i : Nat) := ((prices.drop i).take 4).foldl min 1000000
theorem attribution : best 0 = 569117 ∧ best 4 = 569084 ∧ best 36 = 569079 ∧
    best 4 + 33 = best 0 ∧ best 36 + 5 = best 4 ∧
    492908 + 23 = 492931 ∧ 14784 + 18 = 14802 := by decide
end MinArc.AgePrices

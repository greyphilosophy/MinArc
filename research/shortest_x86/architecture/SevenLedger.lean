import Seven
open Seven
namespace SevenLedger
theorem enumeration : [
  (1, 0, 512),
  (1, 0, 256),
  (1, 0, 128),
  (1, 1, 512),
  (1, 1, 256),
  (1, 1, 128),
  (2, 0, 512),
  (2, 0, 256),
  (2, 0, 128),
  (2, 1, 512),
  (2, 1, 256),
  (2, 1, 128)] = space := by decide

def scores : List Nat := [95716, 95711, 95701, 95717, 95711, 95700, 95718, 95713, 95705, 95718, 95713, 95706]
def order : List Nat := [5, 2, 8, 11, 1, 4, 7, 10, 0, 3, 6, 9]
theorem screen : order.length = space.length ∧ order.Nodup ∧
    order.all (fun i => decide (i < space.length)) = true ∧
    (order.map (fun i => scores[i]!)).Pairwise (· ≤ ·) := by decide

def grid : List (Nat × Nat × Nat) :=
  [
  (0, 1086, price 496287 13313 1086),
  (0, 1080, price 496287 13313 1080),
  (1, 1086, price 496267 13320 1086),
  (1, 1080, price 496267 13320 1080),
  (2, 1086, price 496260 13320 1086),
  (2, 1080, price 496260 13320 1080),
  (3, 1086, price 496315 13281 1086),
  (3, 1080, price 496315 13281 1080),
  (4, 1086, price 496287 13275 1086),
  (4, 1080, price 496287 13275 1080),
  (5, 1086, price 496273 13290 1086),
  (5, 1080, price 496273 13290 1080),
  (6, 1086, price 496292 13315 1086),
  (6, 1080, price 496292 13315 1080),
  (7, 1086, price 496268 13320 1086),
  (7, 1080, price 496268 13320 1080),
  (8, 1086, price 496250 13318 1086),
  (8, 1080, price 496250 13318 1080),
  (9, 1086, price 496326 13282 1086),
  (9, 1080, price 496326 13282 1080),
  (10, 1086, price 496296 13275 1086),
  (10, 1080, price 496296 13275 1080),
  (11, 1086, price 496269 13291 1086),
  (11, 1080, price 496269 13291 1080)]

theorem coverage : grid.map (fun x => (x.1,x.2.1)) =
    (List.range space.length).flatMap (fun i => [(i,1086),(i,1080)]) := by decide

theorem minimum : (11,1080,571243) ∈ grid ∧
    grid.all (fun x => decide (571243 ≤ x.2.2)) = true ∧
    571243 < 571259 := by decide
end SevenLedger

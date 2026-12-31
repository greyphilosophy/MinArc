import Joint
open Joint
theorem generated : [(0, 0, 0), (0, 2, 128), (1, 1, 128), (1, 1, 256), (1, 2, 128), (1, 2, 256), (2, 1, 128), (2, 1, 256), (2, 2, 128), (2, 2, 256)] = space ∧
    [2, 6, 3, 15, 0, 1, 5, 12, 4, 11, 7, 9, 8, 14, 10, 13] = role := by decide

theorem rateBits : (List.range 16).map (fun i => (50100 / 2^i) % 2) =
    role.map (fun j => (15387 / 2^j) % 2) := by decide

def prices : List (Nat × Nat × Nat) := [
 (0,0,price 496323 13233),
 (0,1,price 496323 13247),
 (1,0,price 496269 13291),
 (1,1,price 496269 13284),
 (2,0,price 496278 13291),
 (2,1,price 496278 13287),
 (3,0,price 496292 13276),
 (3,1,price 496292 13280),
 (4,0,price 496268 13292),
 (4,1,price 496268 13288),
 (5,0,price 496292 13276),
 (5,1,price 496292 13280),
 (6,0,price 496284 13294),
 (6,1,price 496284 13298),
 (7,0,price 496297 13295),
 (7,1,price 496297 13300),
 (8,0,price 496274 13290),
 (8,1,price 496274 13294),
 (9,0,price 496297 13295),
 (9,1,price 496297 13300)]

theorem complete : prices.map (fun x => (x.1,x.2.1)) =
    (List.range space.length).flatMap (fun i => [(i,0),(i,1)]) := by decide

theorem minimum : (1,1,571236) ∈ prices ∧
    prices.all (fun x => decide (571236 ≤ x.2.2)) = true := by decide

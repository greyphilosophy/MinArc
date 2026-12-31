-- Generated from the linked image ledger by audit.py
import Init
namespace OnlinePrices

def images : List (Nat × Nat) :=
  [ (495559, 13270),
    (495559, 13280),
    (495558, 13369),
    (495558, 13385),
    (495558, 13349),
    (495558, 13373),
    (495553, 13371),
    (495553, 13377),
    (495551, 13356),
    (495551, 13374),
    (495557, 13388),
    (495557, 13380),
    (495557, 13387),
    (495557, 13385),
    (495557, 13384),
    (495557, 13407),
    (495559, 13387),
    (495559, 13403),
    (495559, 13389),
    (495559, 13408),
    (495559, 13384),
    (495559, 13407) ]

def size (x : Nat × Nat) := x.1 + x.2 + 61369

def independent := ([2, 3, 6, 7, 10, 11, 14, 15, 18, 19] : List Nat).map (fun i => images[i]!)

theorem minimum : 570198 ∈ images.map size ∧
    (images.map size).all (fun n => 570198 ≤ n) = true := by decide

theorem separateMinimum : 570293 ∈ independent.map size ∧
    (independent.map size).all (fun n => 570293 ≤ n) = true := by decide

end OnlinePrices

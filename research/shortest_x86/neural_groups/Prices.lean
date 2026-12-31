import Floor

namespace NeuralGrouping

-- Plan ID is 4*mask + 2*split + adapt. Each entry includes both stream
-- sizes together and the price of the actual linked and packed reader.
def rows : List (Nat × Nat × Nat) := [
  (0, 493761, 14449),
  (1, 493763, 14553),
  (10, 493762, 14559),
  (9, 493762, 14567),
  (11, 493763, 14660),
  (18, 493762, 14559),
  (17, 493762, 14568),
  (19, 493762, 14659),
  (26, 493762, 14560),
  (25, 493765, 14567),
  (27, 493766, 14659),
  (34, 493762, 14560),
  (33, 493764, 14567),
  (35, 493764, 14661),
  (42, 493762, 14561),
  (41, 493762, 14567),
  (43, 493763, 14661),
  (50, 493762, 14560),
  (49, 493763, 14567),
  (51, 493763, 14659),
  (58, 493762, 14560),
  (57, 493766, 14567),
  (59, 493766, 14659)]

def ids : List Nat := [0,1] ++ masks.tail.flatMap fun m => [4*m+2,4*m+1,4*m+3]
def prices := rows.map fun row => cost row.2.1 row.2.2

theorem measured :
    rows.map Prod.fst = ids ∧ rows.length = 23 ∧ 569579 ∈ prices ∧
    prices.all (fun n => decide (569579 ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ prices) : 569579 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2.2 n h)

end NeuralGrouping

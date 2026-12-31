import Init

namespace IndependentPrediction

-- Full linked sizes. The native evidence is checked outside Lean.
def prices : List Nat := [
  1843435 + 1013,
  1267710 + 1154,
  977806 + 1490,
  972012 + 1524,
  961470 + 1594,
  848928 + 2080,
  1034274 + 2086,
  746959 + 2081,
  709980 + 2084,
  700403 + 2085,
  709310 + 2082,
  744000 + 2080,
  840196 + 2084,
  1333389 + 1099,
  1594831 + 1241,
  1234245 + 1571,
  1216944 + 1608,
  1212300 + 1684,
  1162182 + 2170,
  1233904 + 2168,
  1118218 + 2166]

theorem bestMeasured :
    prices.length = 21 ∧ 702488 ∈ prices ∧
    (∀ n ∈ prices, 702488 ≤ n) ∧ 702488 < 1473840 := by
  simp [prices]

end IndependentPrediction

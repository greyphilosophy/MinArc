import Init

namespace AdaptiveRate

def sample : List Nat := [32616, 32699, 32486, 32500, 30747, 30876, 30817, 30973, 29979, 30111, 30121, 30222, 30428, 30217, 30140, 29916, 30573, 30324, 30248, 29996, 30741, 30461, 30396, 30120]

theorem sampleMin : sample.length = 24 ∧ 29916 ∈ sample ∧
    (∀ price ∈ sample, 29916 ≤ price) := by
  simp [sample]

def prices : List Nat := [
  700403 + 2085,
  702024 + 2144,
  703771 + 2149,
  716631 + 2161,
  707341 + 2235,
  707369 + 2263,
  880437 + 2259,
  700634 + 2326,
  700618 + 2390,
  754150 + 2170]

theorem calgary : prices.length = 10 ∧ 702488 ∈ prices ∧
    (∀ price ∈ prices, 702488 ≤ price) ∧ 702488 ≤ 702488 := by
  simp [prices]

end AdaptiveRate

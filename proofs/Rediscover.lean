namespace Rediscover

-- Actual packet lengths are supplied by the external evaluator.
def best (prior : Nat) : List Nat → Nat
  | [] => prior
  | x :: xs => min x (best prior xs)

theorem retain (prior : Nat) (prices : List Nat) : best prior prices ≤ prior := by
  induction prices with
  | nil => exact Nat.le_refl _
  | cons x xs ih => exact Nat.le_trans (Nat.min_le_right _ _) ih

theorem least (prior x : Nat) (prices : List Nat) (h : x ∈ prices) :
    best prior prices ≤ x := by
  induction prices with
  | nil => simp at h
  | cons y ys ih =>
    rcases List.mem_cons.mp h with rfl | tail
    · exact Nat.min_le_left _ _
    · exact Nat.le_trans (Nat.min_le_right _ _) (ih tail)

theorem attained (prior : Nat) (prices : List Nat) :
    best prior prices ∈ prior :: prices := by
  induction prices with
  | nil => simp [best]
  | cons x xs ih =>
    simp only [best]
    by_cases h : x ≤ best prior xs
    · simp [Nat.min_eq_left h]
    · rw [Nat.min_eq_right (Nat.le_of_not_ge h)]
      simp only [List.mem_cons] at *
      exact ih.imp_right Or.inr

end Rediscover

-- One independent packet per Calgary file, in manifest order.
example : (
  Rediscover.best 35229 [48495, 42301, 54653, 42845, 108559, 108814, 108660, 108185] +
  Rediscover.best 313583 [383637, 651477, 650978, 599539, 704339, 704728, 743215, 736284] +
  Rediscover.best 206665 [522891, 520667, 510442, 251198, 566447, 565302, 566388, 577829] +
  Rediscover.best 68434 [68134, 71045, 71920, 72324, 80757, 80710, 80031, 80011, 72405, 74519, 74783, 78238, 52440, 53335] +
  Rediscover.best 144801 [260458, 180538, 327512, 335687, 367446, 368600, 367222, 368135] +
  Rediscover.best 10318 [12352, 17524, 15800, 17487, 18012, 18639, 17932, 19203] +
  Rediscover.best 81506 [140195, 156642, 168113, 190274, 187880, 173122, 216669, 225114, 150368, 181792] +
  Rediscover.best 18559 [22831, 46357, 22694, 45910, 49932, 50062, 49921, 49701] +
  Rediscover.best 29761 [35845, 69036, 69161, 68680, 74676, 74673, 74704, 74745] +
  Rediscover.best 56466 [59811, 71771, 68741, 75366, 102318, 106466, 110093, 113862, 44255, 49180] +
  Rediscover.best 13344 [16486, 34402, 16669, 36083, 38847, 39374, 38822, 38703] +
  Rediscover.best 16256 [19801, 23303, 26638, 40717, 24472, 24551, 24490, 24542] +
  Rediscover.best 11229 [14068, 14470, 14131, 16626, 38487, 39506, 39418, 41422] +
  Rediscover.best 19046 [23221, 29791, 26771, 34315, 79712, 86062, 83222, 83635]) = 996992 := by decide

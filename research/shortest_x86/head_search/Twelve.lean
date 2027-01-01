import Std

namespace MinArc.Twelve

-- At one coded event each index denotes a frozen forecast's Q24 charge.
-- A witness stores a minimizing index. It may depend on the outcome.
structure Event where
  charge : Fin 12 → Nat
  best : Fin 12
  least : ∀ i, charge best ≤ charge i

def minimumCharge (xs : List Event) :=
  (xs.map fun x => x.charge x.best).sum

-- Picking any sequence of indices, even with hindsight, cannot improve
-- on the sum of the pointwise minima. The choices may depend on time.
theorem lower (xs : List Event) (pick : Nat → Fin 12) :
    minimumCharge xs ≤
      (xs.zipIdx.map fun p => p.1.charge (pick p.2)).sum := by
  suffices ∀ n, minimumCharge xs ≤
      ((xs.zipIdx n).map fun p => p.1.charge (pick p.2)).sum from this 0
  induction xs with
  | nil => intro n; simp [minimumCharge]
  | cons x xs ih =>
    intro n
    simp only [List.zipIdx_cons, List.map_cons, List.sum_cons]
    exact Nat.add_le_add (x.least (pick n)) (ih (n+1))

-- The selected probabilities may also be mixtures. For the observed
-- outcome, no in-range value exceeds the best input's probability.
theorem inRange (charge : Nat → Nat)
    (antitone : ∀ a b, a ≤ b → b < 32768 → charge b ≤ charge a)
    (p : Fin 12 → Nat) (i : Fin 12) (q : Nat)
    (hi : p i < 32768) (bound : q ≤ p i) : charge (p i) ≤ charge q :=
  antitone _ _ bound hi

def floorBytes (q : Nat) := (q + 134217727) / 134217728

-- The measured charge and the Q24 arithmetic envelope are hypotheses.
-- A verified arithmetic replay at this floor makes the bound tight for
-- the relaxed problem. It does not provide an outcome-blind selector.
theorem floorBound (minimum selected main : Nat)
    (lo : minimum ≤ selected) (env : selected ≤ main * 134217728) :
    floorBytes minimum ≤ main := by
  unfold floorBytes
  omega

theorem packedBound (minimum selected main packed : Nat)
    (lo : minimum ≤ selected) (env : selected ≤ main * 134217728) :
    floorBytes minimum + 61369 ≤ main + 61369 + packed := by
  have := floorBound _ _ _ lo env
  omega

end MinArc.Twelve

namespace MinArc.Twelve

-- Each entry is the minimum observed charge after adding a model, paired
-- with its measured hindsight replay. Two intermediate rows have one byte
-- of slack. Only matching endpoints certify an attained arithmetic floor.
def measurements : List (Nat × Nat) :=
  [(66169549760204,493002),
   (65869283892979,490765),
   (64344966431112,479408),
   (63652188925867,474246),
   (63212844750485,470973),
   (62970047518860,469164),
   (62815590249524,468013),
   (62815013905024,468009),
   (62674024503128,466959),
   (62613764561577,466510),
   (62547021895733,466012),
   (62547020749018,466012)]

theorem endpoints :
    measurements.length = 12 ∧
    measurements.all (fun p => decide (floorBytes p.1 ≤ p.2 ∧ p.2 ≤ floorBytes p.1 + 1)) = true ∧
    measurements[3]? = some (63652188925867,474246) ∧
    measurements[11]? = some (62547020749018,466012) ∧
    floorBytes 62547020749018 = 466012 ∧ 474246 - 466012 = 8234 := by
  decide

theorem twelveMinimum (xs : List Event) (pick : Nat → Fin 12) (main : Nat)
    (receipt : minimumCharge xs = 62547020749018)
    (envelope : (xs.zipIdx.map fun p => p.1.charge (pick p.2)).sum ≤ main * 134217728) :
    466012 ≤ main := by
  have h := floorBound _ _ _ (lower xs pick) envelope
  rw [receipt] at h
  exact h

theorem remainingGap (main packed : Nat) (lo : 466012 ≤ main) :
    511909 + 15472 ≤ main + 61369 + packed ∧
    (14768 ≤ packed → 542149 ≤ main + 61369 + packed) := by omega

end MinArc.Twelve

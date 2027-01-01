import Std

namespace MinArc.HeadSearch

-- Scaled integer numerators. No claim about floating point rounding.
-- All four heads read the same previous snapshot. Recurrent divisor 16.
def shared (own a b c d : Int) := 8*own + (a+b+c+d)
theorem preserveCommon (x : Int) : shared x x x x x = 12*x := by
  unfold shared
  omega

theorem contractDifference (x y a b c d : Int) :
    shared x a b c d - shared y a b c d = 8*(x-y) := by
  unfold shared
  omega

-- Both the forward input and the gradient use this support.
def usesKey (h : Fin 4) (k : Fin 3) : Prop := h.val = 3 ∨ h.val = k.val
theorem coverage (h : Fin 4) (k : Fin 3) :
    usesKey h k ↔ h = 3 ∨ h.val = k.val := by
  unfold usesKey
  simp [Fin.ext_iff]
  change h.val = 3 ∨ h.val = k.val ↔ h.val = 3 ∨ h.val = k.val
  rfl

theorem uniqueSpecialist (k : Fin 3) :
    ∃ h : Fin 4, h.val < 3 ∧ usesKey h k ∧
      ∀ j : Fin 4, j.val < 3 → usesKey j k → j = h := by
  refine ⟨⟨k.val, by omega⟩, k.isLt, Or.inr rfl, ?_⟩
  intro j hj hjk
  unfold usesKey at hjk
  apply Fin.ext
  simp
  omega

-- The per-region EMA uses the observed squared error only after prediction.
def nextRisk (prior squaredError : Nat) := (31*prior+squaredError)/32
def importance (scale risk : Nat) := 2*scale-risk
theorem routerBound (scale old err : Nat) (ho : old ≤ scale) (he : err ≤ scale) :
    nextRisk old err ≤ scale ∧ scale ≤ importance scale (nextRisk old err) ∧
    importance scale (nextRisk old err) ≤ 2*scale := by
  unfold importance nextRisk
  omega

-- Quarter units multiply both the recurrent and readout updates.
def rate (h : Fin 4) := 2+h.val
theorem distinctRates (i j : Fin 4) :
    2 ≤ rate i ∧ rate i ≤ 5 ∧ (rate i = rate j ↔ i = j) := by
  unfold rate
  rw [Fin.ext_iff]
  omega

-- Each readout sees the accumulated logit including its own correction.
def stages (a b c d : Int) := [a,a+b,a+b+c,a+b+c+d]
theorem residualTarget (y a b c d : Int) :
    (stages a b c d).map (fun z => y-z) =
      [y-a,y-a-b,y-a-b-c,y-a-b-c-d] := by
  simp [stages]
  omega

theorem strictGain (main packed : Nat) :
    main + packed + 61369 < 569173 ↔ main + packed ≤ 507803 := by omega

theorem safeCut (main floor packed : Nat) (lo : floor ≤ packed)
    (h : 507803 < main + floor) : 569173 ≤ main + packed + 61369 := by omega

-- Measured prefix losses in 10^-8 bits, indexed by switch mask.
def losses : List Nat :=
  [2748862537785, 2748704554257, 2748806195972, 2748702479280, 2748862526279, 2748704543774, 2748805722708, 2748702466929, 2748710644579, 2748679031453, 2748831960329, 2748626966374, 2748710451167, 2748679275868, 2748831870494, 2748626091337, 2749198019796, 2748719065263, 2749140782117, 2748687574057, 2749188689852, 2748747764102, 2749031786726, 2748669156524, 2749178353632, 2748687187824, 2749145151407, 2748749064951, 2749107987810, 2748668763877, 2749070145430, 2748722684976]
def ranked := losses.zipIdx
theorem topTwo :
    losses.length = 32 ∧ losses[15]? = some 2748626091337 ∧
    losses[11]? = some 2748626966374 ∧
    ranked.all (fun p => p.2 == 15 || p.2 == 11 || decide (2748626966374 < p.1)) = true := by
  decide

-- A prefix advantage alone cannot exclude a full-stream reversal.
theorem reversibleRanking (a b : Nat) (h : a < b) :
    ∃ tailA tailB : Nat, b + tailB < a + tailA := by
  exact ⟨b-a+1, 0, by omega⟩

end MinArc.HeadSearch

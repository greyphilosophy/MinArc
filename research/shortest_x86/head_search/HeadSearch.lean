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
    main + packed + 61369 < 569139 ↔ main + packed ≤ 507769 := by omega

theorem safeCut (main floor packed : Nat) (lo : floor ≤ packed)
    (h : 507769 < main + floor) : 569139 ≤ main + packed + 61369 := by omega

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

namespace MinArc.HeadEnvelope

-- Each pair is (minimum Q24 charge, bytes emitted by the hindsight replay).
-- The histogram and the arithmetic charge inequality are external premises.
def measured : List (Nat × Nat) :=
  [(66169549760204,493002), (65869283892979,490765),
   (64344966431112,479408), (63652188925867,474246)]

def floorBytes (q : Nat) := (q + 134217727) / 134217728

theorem attained : measured.all (fun r => floorBytes r.1 == r.2) = true := by decide

-- A selector's charge at each event is at least the minimum of the menu.
theorem sumBound (rows : List (Nat × Nat)) (h : ∀ r ∈ rows, r.1 ≤ r.2) :
    (rows.map Prod.fst).sum ≤ (rows.map Prod.snd).sum := by
  induction rows with
  | nil => simp
  | cons r rs ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Nat.add_le_add (h r (by simp)) (ih (fun p hp => h p (by simp [hp])))

theorem selectorFloor (q bytes : Nat)
    (minima : 63652188925867 ≤ q) (envelope : q ≤ 134217728 * bytes) :
    474246 ≤ bytes := by omega

theorem fourForecastGap (q bytes packed : Nat)
    (minima : 63652188925867 ≤ q) (envelope : q ≤ 134217728 * bytes) :
    511909 + 23706 ≤ bytes + 61369 + packed ∧
    (14768 ≤ packed → 550383 ≤ bytes + 61369 + packed) := by
  have := selectorFloor q bytes minima envelope
  omega

end MinArc.HeadEnvelope

namespace MinArc.HeadEnvelope

-- Numerators for the observed symbol. A rounded interpolation staying
-- inside the range of its inputs cannot have a smaller charge.
theorem inRange (loss : Nat → Nat)
    (mono : ∀ a b, a ≤ b → b < 32768 → loss b ≤ loss a)
    (a b c d mix : Nat) (hi : max (max a b) (max c d) < 32768)
    (bound : mix ≤ max (max a b) (max c d)) :
    loss (max (max a b) (max c d)) ≤ loss mix :=
  mono _ _ bound hi

end MinArc.HeadEnvelope

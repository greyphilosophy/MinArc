import Std

namespace MinArc.WeightGeometry

/- The smooth fitter uses real derivatives. These identities use integers
   after clearing denominators. No assumption about floating point rounding
   or the exactness of Fisher scoring for the adaptive learner is needed. -/
abbrev Axis := Fin 6
abbrev Vec := Axis → Int

def cross (mass : Nat) (z : Vec) (i j : Axis) : Int :=
  mass * z i * z j

theorem symmetric (m : Nat) (z : Vec) (i j : Axis) :
    cross m z i j = cross m z j i := by
  unfold cross
  ac_rfl

-- A product of sums includes the off-diagonal terms.
def dot (xs : List Axis) (z v : Vec) : Int :=
  (xs.map (fun i => z i * v i)).sum

theorem expand (xs : List Axis) (f : Axis → Int) (a : Int) :
    (xs.map (fun i => a * f i)).sum = a * (xs.map f).sum := by
  induction xs with
  | nil => simp
  | cons i xs ih => simp only [List.map_cons,List.sum_cons,ih,Int.mul_add]

theorem row (xs : List Axis) (z v : Vec) (m : Nat) (j : Axis) :
    (xs.map (fun i => cross m z j i * v i)).sum = (m:Int) * z j * dot xs z v := by
  unfold dot
  rw [← expand]
  simp only [cross,Int.mul_assoc]

theorem fisher (xs : List Axis) (z v : Vec) (m : Nat) :
    (xs.map (fun j => v j * (xs.map (fun i => cross m z j i * v i)).sum)).sum =
    (m:Int) * dot xs z v * dot xs z v := by
  have aux : ∀ j, v j * (xs.map (fun i => cross m z j i * v i)).sum =
      (m:Int) * dot xs z v * (z j * v j) := by
    intro j
    rw [row]
    ac_rfl
  simp only [aux]
  exact expand xs (fun j => z j * v j) ((m:Int) * dot xs z v)

theorem psd (xs : List Axis) (z v : Vec) (m : Nat) :
    0 ≤ (xs.map (fun j => v j * (xs.map (fun i => cross m z j i * v i)).sum)).sum := by
  rw [fisher,Int.mul_assoc]
  apply Int.mul_nonneg (by omega)
  cases Int.le_total (dot xs z v) 0 with
  | inl h => exact Int.mul_nonneg_of_nonpos_of_nonpos h h
  | inr h => exact Int.mul_nonneg h h

-- For an exact projected coordinate step d, the feasible old point
-- gives (s+k*d)*d ≤ 0. Twice the local change is (2*s+k*d)*d.
theorem descent (s k d : Int) (positive : 0 < k)
    (proj : (s+k*d)*d ≤ 0) : (2*s+k*d)*d ≤ 0 := by
  have h : 0 ≤ k*d*d := by
    rw [Int.mul_assoc]
    apply Int.mul_nonneg (by omega)
    by_cases e : 0 ≤ d
    · exact Int.mul_nonneg e e
    · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
  rw [Int.add_mul] at proj
  rw [Int.add_mul,Int.mul_assoc 2]
  omega

-- A disabled bank stays identically zero on every error trajectory.
def learn (r w e : Int) : Int :=
  max (-393216) (min 393216 (w+(r*e).tdiv 1024))

theorem dropped (errors : List Int) :
    errors.foldl (learn 0) 0 = 0 := by
  induction errors with
  | nil => rfl
  | cons e es ih =>
    have h : learn 0 0 e = 0 := by simp [learn,Int.tdiv]; decide
    rw [List.foldl_cons,h,ih]

theorem irrelevant (xs : List Axis) (z x y : Vec)
    (same : ∀ i, z i = 0 ∨ x i = y i) : dot xs z x = dot xs z y := by
  have eq : ∀ i, z i * x i = z i * y i := by
    intro i
    rcases same i with h | h <;> simp [h]
  simp only [dot,eq]

-- The two row factors and three column factors generate one exact
-- rank-at-most-one 2 x 3 table. A zero first factor is legal.
def entry (a b : Nat) (u : Fin 3 → Nat) (second : Bool) (j : Fin 3) :=
  (if second then b else a) * u j

theorem minor (a b : Nat) (u : Fin 3 → Nat) (i j : Fin 3) :
    entry a b u false i * entry a b u true j =
    entry a b u false j * entry a b u true i := by
  simp only [entry,Bool.false_eq_true,if_false,if_true]
  ac_rfl

theorem factors (a b : Nat) (ha : a < 8) (hb : 1 ≤ b) (hc : b ≤ 8) :
    let tag := 64 + 8*a + b - 1
    64 ≤ tag ∧ tag < 128 ∧ tag / 8 % 8 = a ∧ tag % 8 + 1 = b := by
  dsimp
  omega

theorem safeEntry (a b x : Nat) (h : max a b * x ≤ 255) :
    a*x ≤ 255 ∧ b*x ≤ 255 := by
  exact ⟨Nat.le_trans (Nat.mul_le_mul_right _ (Nat.le_max_left a b)) h,
         Nat.le_trans (Nat.mul_le_mul_right _ (Nat.le_max_right a b)) h⟩

-- For either width, the field and all later fields are recovered.
theorem field (code rest radix : Nat) (width : radix = 16 ∨ radix = 256)
    (fits : code < radix) :
    (code + radix * rest) % radix = code ∧
    (code + radix * rest) / radix = rest := by
  rcases width with rfl | rfl <;> omega

def mixedCost (wide : Nat) := 1 + (24 + 4*wide + 7) / 8
theorem precision (wide : Nat) (h : wide ≤ 6) :
    mixedCost wide = 4 + (wide+1)/2 ∧ (mixedCost wide < 6 ↔ wide ≤ 2) := by
  unfold mixedCost
  omega

-- The sensitivity cost for one coordinate is compared to the change
-- in serialized bytes. The fitter still reprices the integer stream.
theorem trade (penalty oldSide newSide : Int) :
    penalty + 8*newSide < 8*oldSide ↔ penalty < 8*(oldSide-newSide) := by
  omega

def best (prior : Nat) (xs : List Nat) := xs.foldl min prior
theorem selection (p : Nat) (xs : List Nat) :
    best p xs ≤ p ∧ (∀ n ∈ xs, best p xs ≤ n) ∧
    (best p xs = p ∨ best p xs ∈ xs) := by
  induction xs generalizing p with
  | nil => simp [best]
  | cons a xs ih =>
    obtain ⟨hp,hx,att⟩ := ih (min p a)
    simp only [best,List.foldl_cons,List.mem_cons] at *
    refine ⟨by omega,?_,?_⟩
    · intro n hn
      rcases hn with rfl | hn
      · omega
      · exact hx n hn
    · rcases att with h | h
      · by_cases cmp : p ≤ a
        · left; omega
        · right; left; omega
      · exact Or.inr (Or.inr h)

-- Inside a one-byte band select the smallest description. The witness
-- starts at an attained lowest surrogate loss. Units may be scaled.
structure Trial where
  loss : Int
  side : Nat

def band (anchor : Trial) (delta : Nat) (xs : List Trial) :=
  xs.filter fun t => decide (t.loss ≤ anchor.loss + delta)

def shortest (a : Trial) (d : Nat) (xs : List Trial) :=
  best a.side ((band a d xs).map Trial.side)

theorem nearOptimal (a : Trial) (d : Nat) (xs : List Trial) :
    (∀ t ∈ xs, t.loss ≤ a.loss + d → shortest a d xs ≤ t.side) ∧
    ∃ t ∈ a :: xs, t.loss ≤ a.loss + d ∧ t.side = shortest a d xs := by
  obtain ⟨_,bound,att⟩ := selection a.side ((band a d xs).map Trial.side)
  constructor
  · intro t h e
    exact bound _ (List.mem_map.mpr ⟨t,by simp [band,h,e],rfl⟩)
  · rcases att with h | h
    · exact ⟨a,by simp,by omega,h.symm⟩
    · obtain ⟨t,ht,ht'⟩ := List.mem_map.mp h
      simp only [band,List.mem_filter,decide_eq_true_eq] at ht
      exact ⟨t,by simp [ht.1],ht.2,ht'⟩

def archive (fixed : Nat) (p : Nat × Nat) := fixed + p.1 + p.2

theorem noRegression (incumbent fixed : Nat) (prices : List (Nat × Nat)) :
    best incumbent (prices.map (archive fixed)) ≤ incumbent :=
  (selection _ _).1

theorem sameRates {R : Type} (stream : R → Nat) (r : R) (a b fixed : Nat)
    (cheaper : a ≤ b) :
    archive fixed (a,stream r) ≤ archive fixed (b,stream r) := by
  simp only [archive]
  omega

-- The witnesses below use external measured byte counts. The prior includes
-- the six native members, exact splice minimum and exact one-op V minimum.
-- Each pair is (serialized rate description, terminated arithmetic body).
def CalgaryFixed := 48 + 40 + 83 + 42086 + 19511
def CalgaryPrior := 88 + best 811327 [654269, 635160, 622698, 622200, 3141623, 2955364, 2413109]
def CalgaryPrices : List (Nat × Nat) := [(5,560514), (6,560520), (5,560525), (6,560523), (5,560522), (4,560514), (4,560479), (4,560478), (4,560479), (4,560479)]
theorem CalgaryMinimum :
    CalgaryPrior = 622288 ∧
    best CalgaryPrior (CalgaryPrices.map (archive CalgaryFixed)) = 622250 ∧
    archive CalgaryFixed (4,560478) = 622250 := by
  decide

def CanterburyFixed := 48 + 40 + 57 + 19714
def CanterburyPrior := 88 + best 439928 [362380, 336792, 329269, 328770, 2810785, 2771290, 1898396]
def CanterburyPrices : List (Nat × Nat) := [(5,308993), (5,308992), (5,308992), (5,308991), (5,308920), (4,308993), (4,308984), (4,308984), (4,308984), (4,308985)]
theorem CanterburyMinimum :
    CanterburyPrior = 328858 ∧
    best CanterburyPrior (CanterburyPrices.map (archive CanterburyFixed)) = 328784 ∧
    archive CanterburyFixed (5,308920) = 328784 := by
  decide

theorem combined :
    CalgaryPrior + CanterburyPrior = 951146 ∧
    622250 + 328784 + 112 = CalgaryPrior + CanterburyPrior := by decide

-- For these two files, adding a shared reader leaves the same winner.
-- If a full installation must also be shipped, the old pair wins.
def sharedReader := 88712 + 76512 + 35872 + 1937
def ordinaryTools := 895323 - 342752
theorem distribution :
    sharedReader = 203033 ∧
    min (951146 + sharedReader) (951034 + sharedReader) = 1154067 ∧
    min (951146 + ordinaryTools + 342752) (951034 + ordinaryTools + 375528) =
      1846469 ∧
    951034 + ordinaryTools + 375528 = 1846469 + 32664 := by decide

end MinArc.WeightGeometry

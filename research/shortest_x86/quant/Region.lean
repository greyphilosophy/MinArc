import Init

namespace QuantRegion

structure Family where
  lo : Nat
  hi : Nat
  decoder : Nat
  model : Nat
  perWeight : Nat
  floorBits : Nat
  baseline : Nat
  gain : Nat

structure Code where
  width : Nat
  decoder : Nat
  model : Nat
  weights : Nat
  payload : Nat
  other : Nat

def Code.bits (c : Code) :=
  c.decoder + c.model + c.weights + c.payload + c.other

def Covers (f : Family) (c : Code) : Prop :=
  f.lo ≤ c.width ∧ c.width ≤ f.hi ∧
  f.decoder ≤ c.decoder ∧ f.model ≤ c.model ∧
  f.perWeight * c.width ≤ c.weights ∧
  f.floorBits ≤ c.payload ∧ f.baseline ≤ c.payload + f.gain * c.width

def Region (f : Family) (b n : Nat) : Prop :=
  f.lo ≤ n ∧ n ≤ f.hi ∧
  f.decoder + f.model + f.perWeight*n + f.floorBits < b ∧
  f.decoder + f.model + f.perWeight*n + f.baseline < b + f.gain*n

theorem necessary {f : Family} {c : Code} {b : Nat}
    (h : Covers f c) (win : c.bits < b) : Region f b c.width := by
  unfold Covers at h
  unfold Code.bits at win
  unfold Region
  omega

-- Every discrete alternative needs coverage, including alternative serializations.
theorem minimum (valid : Code → Prop) (menu : List Family) (best : Code)
    (attained : valid best)
    (cover : ∀ c, valid c → ∃ f ∈ menu, Covers f c)
    (resolved : ∀ f ∈ menu, ∀ c, valid c → Covers f c →
      Region f best.bits c.width → best.bits ≤ c.bits) :
    valid best ∧ ∀ c, valid c → best.bits ≤ c.bits := by
  refine ⟨attained, ?_⟩
  intro c hc
  obtain ⟨f, hm, hf⟩ := cover c hc
  by_cases win : c.bits < best.bits
  · exact resolved f hm c hc hf (necessary hf win)
  · omega

-- Magnitudes of no-feedback updates from zero, for any history routing.
def frozenRun (rate : Nat) : List Nat → Prop
  | [] => True
  | e :: es => e / rate = 0 ∧ frozenRun rate es

theorem zeroUpdates (rate : Nat) (hr : 32767 < rate) (es : List Nat)
    (bounded : ∀ e ∈ es, e ≤ 32767) : frozenRun rate es := by
  induction es with
  | nil => trivial
  | cons e es ih =>
    have he := bounded e (by simp)
    exact ⟨Nat.div_eq_of_lt (by omega), ih (fun x hx => bounded x (by simp [hx]))⟩

end QuantRegion

namespace QuantRegion

def small : Family := ⟨0, 100, 12, 8, 3, 60, 100, 7⟩
def large : Family := ⟨0, 100, 15, 8, 3, 60, 100, 7⟩

theorem exampleRegion (n : Nat) :
    (Region small 100 n ↔ n = 6) ∧ ¬ Region large 100 n := by
  simp only [Region, small, large]
  omega

end QuantRegion

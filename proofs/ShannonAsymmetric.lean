import Init

namespace Shannon.Asymmetric

-- 1. Separate calibration on two complementary events. Likelihood
-- numerators are comparable when all alternatives use the same grid.
-- Any tied predictor belongs to the independent product family.
theorem unfoldGain {α : Type} (left right : α → Nat) (lo hi tied : α)
    (hl : ∀ q, left q ≤ left lo) (hr : ∀ q, right q ≤ right hi) :
    left tied * right tied ≤ left lo * right hi :=
  Nat.mul_le_mul (hl tied) (hr tied)

-- 2. Keep the two components doubled to avoid parity loss on odd sums.
def even2 (x y : Int) := x+y
def odd2 (x y : Int) := x-y

theorem recover (x y : Int) :
    even2 x y + odd2 x y = 2*x ∧ even2 x y - odd2 x y = 2*y := by
  unfold even2 odd2
  omega

theorem tiedExactly (x y : Int) : even2 x y = 0 ↔ y = -x := by
  unfold even2
  omega

-- 3. The best nonempty interval ending at a new point either starts
-- there or extends the best suffix of the previous prefix.
def endings (last : Int) (prior : List Int) :=
  last :: prior.map (fun v => v+last)

def Best (x : Int) (xs : List Int) := x ∈ xs ∧ ∀ v ∈ xs, v ≤ x

theorem extend (x last : Int) (xs : List Int) (h : Best x xs) :
    Best (max last (x+last)) (endings last xs) := by
  constructor
  · unfold endings
    by_cases hx : last ≤ x+last
    · rw [show max last (x+last) = x+last by omega]
      exact List.mem_cons_of_mem _ (List.mem_map.mpr ⟨x,h.1,rfl⟩)
    · rw [show max last (x+last) = last by omega]
      simp
  · intro v hv
    rcases List.mem_cons.mp hv with eq | mem
    · omega
    obtain ⟨y,hy,e⟩ := List.mem_map.mp mem
    have := h.2 y hy
    omega

structure Region where
  lo : Nat
  hi : Nat
  mode : Nat

def accepts (s : Region) (p dir : Nat) :=
  s.lo ≤ p ∧ p < s.hi ∧ (s.mode = 2 ∨ s.mode = dir)

def apart (s t : Region) :=
  s.hi ≤ t.lo ∨ t.hi ≤ s.lo ∨ (s.mode ≠ 2 ∧ t.mode ≠ 2 ∧ s.mode ≠ t.mode)

theorem exclusive (s t : Region) (p dir : Nat) (h : apart s t) :
    ¬ (accepts s p dir ∧ accepts t p dir) := by
  unfold accepts
  unfold apart at h
  omega

-- 4. Direction uses only consecutive original forecasts. The state
-- advances on every event, including inferred bits.
def confidence (p : Nat) := if p < 16384 then 32767-2*p else 2*p-32767
def advance (previous p : Nat) :=
  (if previous < confidence p then 1 else 0, confidence p)

theorem complement (p : Nat) (hp : p < 32768) :
    confidence (32767-p) = confidence p := by
  unfold confidence
  split <;> split <;> omega

theorem nextIndependent (old other p q : Nat) :
    advance (advance old p).2 q = advance (advance other p).2 q := rfl

theorem equalConfidence (p : Nat) : (advance (confidence p) p).1 = 0 := by
  simp [advance]

-- 5. Quantize to a representative of the same grid cell on one side.
def quant (p step bias : Nat) := p / step * step + bias

theorem sameCell (p step bias : Nat) (hb : bias < step) :
    quant p step bias / step = p / step := by
  unfold quant
  rw [Nat.add_comm, Nat.add_mul_div_right _ _ (by omega : 0 < step),
      Nat.div_eq_of_lt hb, Nat.zero_add]

theorem inside (p step bias : Nat) (hb : bias < step) (hp : p < 32768)
    (hs : step ∣ 32768) : quant p step bias < 32768 := by
  obtain ⟨n, hn⟩ := hs
  have h := (Nat.div_lt_iff_lt_mul (by omega : 0 < step)).mpr
    (show p < n*step by rw [Nat.mul_comm, ← hn]; exact hp)
  have b := Nat.mul_le_mul_right step (show p/step+1 ≤ n by omega)
  rw [Nat.succ_mul, Nat.mul_comm n step, ← hn] at b
  unfold quant
  omega

end Shannon.Asymmetric

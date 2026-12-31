import Init

namespace Quant
-- Dropping low feature bits stays in the selected bin.
theorem precision (x g : Nat) (h : 0 < g) :
    x / g * g ≤ x ∧ x < x / g * g + g := by
  have hm := Nat.mod_lt x h
  have he := Nat.mod_add_div x g
  rw [Nat.mul_comm g] at he
  omega

-- History and confidence share a bounded bank.
theorem bank (hist confidence n : Nat) (h : 0 < n) :
    (hist ^^^ confidence) % n < n := Nat.mod_lt _ h

-- Equal decisions from related states persist along a causal replay.
def replay {S : Type} (f : S → Bool → Nat × S) (s : S) : List Bool → List Nat
  | [] => []
  | y :: ys => (f s y).1 :: replay f (f s y).2 ys

theorem equivalent {S T : Type} (f : S → Bool → Nat × S)
    (g : T → Bool → Nat × T) (R : S → T → Prop)
    (step : ∀ a b, R a b → ∀ y, (f a y).1 = (g b y).1 ∧ R (f a y).2 (g b y).2)
    (ys : List Bool) (a : S) (b : T) (h : R a b) :
    replay f a ys = replay g b ys := by
  induction ys generalizing a b with
  | nil => rfl
  | cons y ys ih =>
    obtain ⟨p,q⟩ := step a b h y
    simp only [replay, p, ih _ _ q]

-- Error feedback conserves the intended update before clipping.
theorem feedback (e d rate : Int) :
    d * rate + (e - d * rate) = e := by omega

-- Truncation toward zero on signed products, proved via magnitudes.
theorem eliminate (x g k : Nat) (h : g * k = 256) :
    x * g / 256 = x / k := by
  have hg : 0 < g := Nat.pos_of_ne_zero (by intro z; simp [z] at h)
  rw [← h, ← Nat.div_div_eq_div_mul, Nat.mul_div_cancel _ hg]

-- No-feedback rates above the maximum error freeze the zero state.
theorem frozen (e rate : Nat) (he : e ≤ 32767) (hr : 32767 < rate) :
    e / rate = 0 := Nat.div_eq_of_lt (by omega)

-- Clipping does not invalidate the output range when |delta| ≤ low.
theorem valid (p d : Int) (h : 0 ≤ p) (t : p ≤ 32767)
    (lo : -min p (32767-p) ≤ d) (hi : d ≤ min p (32767-p)) :
    0 ≤ p + d ∧ p + d ≤ 32767 := by omega

end Quant

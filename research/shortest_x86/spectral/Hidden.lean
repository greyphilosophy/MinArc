import Spectral

namespace MinArc.Spectral.Hidden

-- Each entry indexes a frequency k/4096. The encoder sends the selected
-- indices. The decoder never needs the trace or a floating-point FFT.
def phase (t k : Nat) := ((t*k)/256)%16

theorem foldedPhase (t k : Nat) : phase (t%4096) k = phase t k := by
  have h : (t%4096*k)%4096 = t*k%4096 := by
    rw [Nat.mul_mod (t%4096), Nat.mod_mod, ← Nat.mul_mod]
  unfold phase
  omega

-- Folding equal phases preserves a linear correlation, including partial
-- final periods. The integer weights can represent either quadrature.
def response (f : Nat → Int) (rows : List (Nat × Int)) :=
  (rows.map fun r => f r.1 * r.2).sum

theorem foldResponse (f : Nat → Int) (periodic : ∀ t, f (t%4096) = f t)
    (rows : List (Nat × Int)) :
    response f (rows.map fun r => (r.1%4096,r.2)) = response f rows := by
  simp [response,List.map_map,Function.comp_def,periodic]

theorem combine (f : Nat → Int) (t : Nat) (a b : Int) :
    f t * a + f t * b = f t * (a+b) := (Int.mul_add _ _ _).symm

-- Three distinct sorted ranks cannot beat the leading three for additive
-- power. Ranking the floating point FFT itself remains empirical.
theorem topThree (power : Nat → Nat)
    (ordered : ∀ i j, i ≤ j → power j ≤ power i)
    (i j k : Nat) (ij : i < j) (jk : j < k) :
    power i + power j + power k ≤ power 0 + power 1 + power 2 := by
  have x := ordered 0 i (by omega)
  have y := ordered 1 j (by omega)
  have z := ordered 2 k (by omega)
  omega

def unpack (lo hi : Nat) := lo+256*hi

theorem wire (k : Nat) (h : k < 2048) :
    k%256 < 256 ∧ k/256 < 256 ∧ unpack (k%256) (k/256) = k := by
  unfold unpack
  omega

def gate (x bias : Int) := max 0 (x+bias) - max 0 bias

theorem centered (bias : Int) : gate 0 bias = 0 := by simp [gate]

theorem gateBound (x bias : Int) (h : -8 ≤ x ∧ x ≤ 8) :
    -8 ≤ gate x bias ∧ gate x bias ≤ 8 := by
  unfold gate
  omega

theorem nonlinear : gate (-4) 0 + gate 4 0 ≠ gate (-4+4) 0 := by decide

theorem productBound (w x bias : Int) (hw : -8192 ≤ w ∧ w ≤ 8192)
    (hx : -8 ≤ x ∧ x ≤ 8) :
    -65536 ≤ w*gate x bias ∧ w*gate x bias ≤ 65536 := by
  have h := gateBound x bias hx
  by_cases g : 0 ≤ gate x bias
  · have a := Int.mul_le_mul_of_nonneg_right hw.2 g
    have b := Int.mul_le_mul_of_nonneg_right hw.1 g
    omega
  · have a := Int.mul_le_mul_of_nonneg_right hw.2 (show 0 ≤ -gate x bias by omega)
    have b := Int.mul_le_mul_of_nonneg_right hw.1 (show 0 ≤ -gate x bias by omega)
    simp only [Int.mul_neg] at a b
    omega

-- Each mask picks a subset of the three ranked bins. One pair per bin.
def choose (a b c : Nat) (x y z : Bool) :=
  (if x then [a] else []) ++ (if y then [b] else []) ++ (if z then [c] else [])

theorem width (a b c : Nat) (x y z : Bool) :
    2 * (choose a b c x y z).length ≤ 6 := by
  cases x <;> cases y <;> cases z <;> simp [choose]

theorem menus (a b c : Nat) (x y z : Bool) :
    choose a b c x y z ∈ [[],[a],[b],[a,b],[c],[a,c],[b,c],[a,b,c]] := by
  cases x <;> cases y <;> cases z <;> simp [choose]

end MinArc.Spectral.Hidden

namespace MinArc.Spectral.Hidden

-- Signed division in the native predictor truncates toward zero.
theorem quotient (v : Int) (h : -393216 ≤ v ∧ v ≤ 393216)
    :
    -3072 ≤ v.tdiv 128 ∧ v.tdiv 128 ≤ 3072 := by
  cases v <;> simp [Int.tdiv] at * <;> omega

theorem correction (score room : Int) (h : -3072 ≤ score ∧ score ≤ 3072)
    (r : 0 < room) :
    -room < (score*room).tdiv 32768 ∧ (score*room).tdiv 32768 < room := by
  have a := Int.mul_le_mul_of_nonneg_right h.1 (show 0 ≤ room by omega)
  have b := Int.mul_le_mul_of_nonneg_right h.2 (show 0 ≤ room by omega)
  generalize score*room = t at *
  cases t <;> simp [Int.tdiv] at * <;> omega

theorem validProbability (p n sum : Int) (hp : 0 ≤ p ∧ p < n)
    (hs : -393216 ≤ sum ∧ sum ≤ 393216) :
    let out := p + ((sum.tdiv 128)*min p (n-p)).tdiv 32768
    0 ≤ out ∧ out < n := by
  by_cases h : p = 0
  · subst p
    simp [show min 0 n = 0 by omega, Int.tdiv,hp.2]
  · have q := quotient sum hs
    have k := correction _ (min p (n-p)) q (by omega)
    dsimp only
    omega

end MinArc.Spectral.Hidden

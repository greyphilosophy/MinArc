import Init
import Init.Omega

namespace MinArc.Recurrent

-- Removing each used code leaves room for all remaining distinct codes.
theorem fits (codes pool : List Nat) (unique : codes.Nodup)
    (inside : ∀ x ∈ codes, x ∈ pool) : codes.length ≤ pool.length := by
  induction codes generalizing pool with
  | nil => simp
  | cons a xs ih =>
    obtain ⟨absent, rest⟩ := List.nodup_cons.mp unique
    have mem := inside a (by simp)
    have h := ih (pool.erase a) rest (by
      intro x hx
      have ne : x ≠ a := by intro e; subst x; exact absent hx
      exact (List.mem_erase_of_ne ne).mpr (inside x (by simp [hx])))
    rw [List.length_erase_of_mem mem] at h
    have nz : pool.length ≠ 0 := by
      intro e
      simp [List.length_eq_zero_iff.mp e] at mem
    simp only [List.length_cons]
    omega

-- Distinct observed keys must decode from distinct storage codes.
theorem storage (codes : List Nat) (decode : Nat → Nat)
    (width bits side : Nat) (keys : (codes.map decode).Nodup)
    (bounded : ∀ x ∈ codes, x < 2^(width*bits+side)) :
    codes.length ≤ 2^(width*bits+side) := by
  have nd : codes.Nodup := by
    induction codes with
    | nil => simp
    | cons a xs ih =>
      rw [List.map_cons, List.nodup_cons] at keys
      apply List.nodup_cons.mpr
      exact ⟨fun hx => keys.1 (List.mem_map_of_mem hx), ih keys.2
        (fun x hx => bounded x (by simp [hx]))⟩
  have h := fits codes (List.range (2^(width*bits+side))) nd
    (fun x hx => List.mem_range.mpr (bounded x hx))
  simpa using h

-- Each hidden coordinate contributes one outer product over probes and
-- nodes. A rank witness excludes every shorter sum of such terms.
variable {Term Matrix : Type}
def Needs (render : List Term → Matrix) (target : Matrix) (r : Nat) : Prop :=
  ∀ terms, render terms = target → r ≤ terms.length

theorem widthFloor {render : List Term → Matrix} {target : Matrix} {r w bypass : Nat}
    (rank : Needs render target r) (hidden extra : List Term)
    (hw : hidden.length ≤ w) (he : extra.length ≤ bypass)
    (exactFit : render (hidden ++ extra) = target) :
    r ≤ w + bypass := by
  have h := rank _ exactFit
  rw [List.length_append] at h
  omega

-- A step may change several independent directions, even when its nominal
-- gradient is rank one. Bound the actual change, including rounding.
theorem budget (steps : List (List Term)) (speed : Nat)
    (limit : ∀ s ∈ steps, s.length ≤ speed) :
    steps.flatten.length ≤ steps.length * speed := by
  induction steps with
  | nil => simp
  | cons s ss ih =>
    have a := limit s (by simp)
    have b := ih (fun x hx => limit x (by simp [hx]))
    rw [List.flatten_cons, List.length_append, List.length_cons, Nat.succ_mul]
    omega

theorem speedFloor {render : List Term → Matrix} {delta : Matrix} {r speed : Nat}
    (rank : Needs render delta r) (steps : List (List Term))
    (limit : ∀ s ∈ steps, s.length ≤ speed)
    (change : render steps.flatten = delta) :
    r ≤ steps.length * speed :=
  Nat.le_trans (rank _ change) (budget steps speed limit)

-- A second speed constraint applies even to nonlinear update paths:
-- a bounded change in a fixed scalar probe accumulates at most linearly.
theorem drift (score : Nat → Nat) (speed : Nat)
    (step : ∀ i, score (i+1) ≤ score i + speed) (n : Nat) :
    score n ≤ score 0 + n*speed := by
  induction n with
  | zero => simp
  | succ n ih =>
    have h := step n
    rw [Nat.succ_mul]
    omega

theorem stateBits (n : Nat) (fitsAll : 2252812 ≤ 2^n) : 22 ≤ n := by
  by_cases h : n ≤ 21
  · have k := Nat.pow_le_pow_right (by decide : 0 < 2) h
    omega
  · omega

theorem bookPrefix (width skip : Nat) (h : 64 ≤ width + skip) (pure : skip = 0) :
    64 ≤ width := by omega

theorem firstFour (speed : Nat) (h : 6 ≤ 2*speed) : 3 ≤ speed := by omega

-- Equal starting state and common inputs force identical next forecasts.
-- Distinguishing queries may be different for every pair of histories.
def advance {S : Type} (step : S → Bool → S) (s : S) (xs : List Bool) : S :=
  xs.foldl step s

theorem distinguish {S : Type} (step : S → Bool → S) (predict : S → Nat)
    (x y : S) (history : List Bool)
    (different : predict (advance step x history) ≠ predict (advance step y history)) :
    x ≠ y := by
  intro e
  exact different (by rw [e])

-- If a coordinate holds at most b bits, no side state is available,
-- and 22 bits are required, this many coordinates are unavoidable.
theorem quantized (w b : Nat) (hb : 0 < b) (h : 22 ≤ w*b) :
    (22+b-1)/b ≤ w := by
  apply Nat.le_of_lt_succ
  rw [Nat.div_lt_iff_lt_mul hb, Nat.succ_mul]
  omega

theorem ninth (speed : Nat) (h : 8 ≤ 1*speed) : 8 ≤ speed := by omega

-- Exact interpolation of a linear probe response matrix is a sum of
-- coordinate outer products. This statement allows separate bypass terms.
abbrev Axis := (Nat → Int) × (Nat → Int)

def outerSum : List Axis → Nat → Nat → Int
  | [], _, _ => 0
  | (u,v) :: rest, i, j => u i * v j + outerSum rest i j

theorem appendAxes (a b : List Axis) (i j : Nat) :
    outerSum (a ++ b) i j = outerSum a i j + outerSum b i j := by
  induction a with
  | nil => simp [outerSum]
  | cons t ts ih =>
    rcases t with ⟨u,v⟩
    simp [outerSum, ih, Int.add_assoc]

theorem exactHead (target : Nat → Nat → Int) (rank : Needs outerSum target 64)
    (axes : List Axis) (exactFit : ∀ i j, outerSum axes i j = target i j) :
    64 ≤ axes.length := rank axes (funext fun i => funext (exactFit i))

theorem predictiveBits (n : Nat) (enough : 2105634 ≤ 2^n) : 22 ≤ n := by
  by_cases h : n ≤ 21
  · have k := Nat.pow_le_pow_right (by decide : 0 < 2) h
    omega
  · omega

-- Sum of all depth-n path numerators from one deterministic starting
-- state. The two inclusive split upper factors sum to 65538.
def mass {S : Type} (p : S → Nat) (next : S → Bool → S) : Nat → S → Nat
  | 0, _ => 1
  | n+1, s => (p s + 1)*mass p next n (next s true) +
               (65537-p s)*mass p next n (next s false)

theorem treeMass {S : Type} (p : S → Nat) (next : S → Bool → S)
    (hp : ∀ s, p s ≤ 65535) (n : Nat) (s : S) :
    mass p next n s = 65538^n := by
  induction n generalizing s with
  | zero => simp [mass]
  | succ n ih =>
    have h := hp s
    rw [mass, ih, ih, ← Nat.add_mul, show p s + 1 + (65537-p s) = 65538 by omega,
        Nat.pow_succ, Nat.mul_comm]

-- Charge each cheap distinct block once to a witnessing start state.
theorem discounts (cheap states massSum k : Nat)
    (_positive : 0 < cheap)
    (cost : cheap * (65536^32 + 1) ≤ massSum * 2^k)
    (pool : massSum ≤ states*65538^32) :
    cheap ≤ (states*65538^32*2^k-1)/65536^32 := by
  have h := Nat.le_trans cost (Nat.mul_le_mul_right (2^k) pool)
  rw [Nat.mul_add, Nat.mul_one] at h
  apply (Nat.le_div_iff_mul_le (by decide : 0 < 65536^32)).mpr
  omega

-- A block paying for k levels has numerator at most denominator/2^k.
-- Products compose even when states and intervals cross block boundaries.
theorem levels (n d k m e j : Nat) (a : n*2^k ≤ d) (b : m*2^j ≤ e) :
    n*m*2^(k+j) ≤ d*e := by
  rw [Nat.pow_add]
  calc
    _ = (n*2^k)*(m*2^j) := by ac_rfl
    _ ≤ _ := Nat.mul_le_mul a b

theorem elevenStates :
    ([483807,477062,467106,452092,430241,399315,356159,299944,
      235548,170489,109921,55750,9278] : List Nat).sum = 493339*8 ∧
      492914 < 493339 := by decide

theorem streamBits (b : Nat) (h : 12 ≤ 2^b) : 4 ≤ b := by
  by_cases k : b ≤ 3
  · have x := Nat.pow_le_pow_right (by decide : 0 < 2) k
    omega
  · omega

end MinArc.Recurrent

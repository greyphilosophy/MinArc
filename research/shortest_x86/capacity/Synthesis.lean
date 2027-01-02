import Std

namespace MinArc.Synthesis

-- Positive-total histograms, compared without rounding.
structure Hist where
  count : Nat → Nat
  total : Nat
  pos : 0 < total

def Same (a b : Hist) := ∀ i, a.count i * b.total = b.count i * a.total

theorem equivalent : Equivalence Same where
  refl a i := rfl
  symm h i := (h i).symm
  trans {a b c} h g i := by
    apply Nat.eq_of_mul_eq_mul_right b.pos
    calc
      _ = a.count i * b.total * c.total := by ac_rfl
      _ = b.count i * a.total * c.total := by rw [h i]
      _ = b.count i * c.total * a.total := by ac_rfl
      _ = c.count i * b.total * a.total := by rw [g i]
      _ = _ := by ac_rfl

theorem pooled (a b : Hist) (h : Same a b) (i : Nat) :
    (a.count i + b.count i) * a.total = a.count i * (a.total + b.total) := by
  rw [Nat.add_mul, Nat.mul_add, h i]

-- Unreduced likelihood fractions avoid logs, floats and rounding.
-- Counts are taken over the supplied finite alphabet. 0^0 contributes 1.
def likelihood (a : Hist) (alphabet : List Nat) : Nat × Nat :=
  ((alphabet.map fun i => a.count i ^ a.count i).foldl (· * ·) 1, a.total ^ a.total)

def merge (a b : Hist) : Hist :=
  ⟨fun i => a.count i + b.count i, a.total + b.total, Nat.add_pos_left a.pos _⟩

def gain (a b : Hist) (xs : List Nat) :=
  let x := likelihood a xs
  let y := likelihood b xs
  let z := likelihood (merge a b) xs
  (x.1*y.1*z.2, x.2*y.2*z.1)

-- At least k ideal bits saved iff the split likelihood dominates
-- the pooled likelihood scaled by 2^k, by cross multiplication.
def dominates (a b : Nat × Nat) := b.1*a.2 ≤ a.1*b.2

theorem exactBits (a b : Hist) (xs : List Nat) (k : Nat) :
    let x := likelihood a xs
    let y := likelihood b xs
    let z := likelihood (merge a b) xs
    (gain a b xs).2 * 2^k ≤ (gain a b xs).1 ↔
    dominates (x.1*y.1,x.2*y.2) (z.1*2^k,z.2) := by
  simp only [gain, dominates]
  apply Iff.of_eq
  congr 1
  ac_rfl

-- Separate objective used for the mode partition. A common prediction
-- cannot obtain more hits than the two independent modes.
theorem mergeLoss (a b : Hist) (i j k : Nat)
    (ha : a.count k ≤ a.count i) (hb : b.count k ≤ b.count j) :
    a.count k + b.count k + ((a.count i + b.count j) -
      (a.count k + b.count k)) = a.count i + b.count j := by omega

-- One representative for each distinct mode. Any exact discrete bottleneck
-- must distinguish these representatives, and identity attains the bound.
theorem injectBound (n w : Nat) (f : Nat → Nat)
    (bound : ∀ i, i < n → f i < w)
    (inj : ∀ i j, i < n → j < n → f i = f j → i = j) : n ≤ w := by
  induction n generalizing w f with
  | zero => omega
  | succ n ih =>
    have hn := bound n (by omega)
    let g := fun i => if f i < f n then f i else f i - 1
    have ne : ∀ i, i < n → f i ≠ f n := by
      intro i hi e
      have := inj i n (by omega) (by omega) e
      omega
    have h : n ≤ w-1 := by
      apply ih (w-1) g
      · intro i hi
        have := bound i (by omega)
        have := ne i hi
        unfold g
        split <;> omega
      · intro i j hi hj e
        have := ne i hi
        have := ne j hj
        apply inj i j (by omega) (by omega)
        unfold g at e
        split at e <;> split at e <;> omega
    omega

theorem bottleneck (n w : Nat) (enc dec : Nat → Nat)
    (bound : ∀ i, i < n → enc i < w)
    (h : ∀ i, i < n → dec (enc i) = i) : n ≤ w := by
  apply injectBound n w enc bound
  intro i j hi hj e
  exact (h i hi).symm.trans ((congrArg dec e).trans (h j hj))

theorem attainable (n : Nat) : ∀ i : Nat, i < n → id i < n ∧ id (id i) = i :=
  fun _ hi => ⟨hi,rfl⟩

def group (pivot : Nat) (mode : Option Nat) := decide (mode = some pivot)
theorem share (p : Nat) {x y : Option Nat} (h : x = y) : group p x = group p y := by rw [h]

def lagByte (revPrefix : List Nat) (lag : Nat) := (revPrefix[lag-1]?).getD 0
theorem older (xs : List Nat) (x k : Nat) :
    lagByte (x :: xs) (k+2) = lagByte xs (k+1) := by simp [lagByte]

def route (table : Nat → Bool) (past : List Nat) (lag : Nat) :=
  table (lagByte past.reverse lag)

theorem causal (t : Nat → Bool) (a b : List Nat) (n l : Nat)
    (h : a.take n = b.take n) : route t (a.take n) l = route t (b.take n) l := by rw [h]

theorem latest (t : Nat → Bool) (xs : List Nat) (x : Nat) :
    route t (xs ++ [x]) 1 = t x := by simp [route, lagByte]

def split (mass n : Nat) := max 1 (min 31 (32*mass/n))
theorem bothBanks (m n : Nat) : 0 < split m n ∧ split m n < 32 := by unfold split; omega

def family (n lag rank mass : Nat) :=
  let s := split mass n
  [[lag,27,s,rank]] ++ (if rank = 27 then [] else [[lag,rank,s,rank]])

def grid (n : Nat) (stats : List (Nat × Nat)) :=
  [[0,27,0,0]] ++ (((stats.map Prod.fst).eraseDups.filter (· != 27)).map fun w => [0,w,0,w]) ++ stats.zipIdx.flatMap fun ((r,m),i) => family n (i+1) r m

theorem rankIncluded (n l r m : Nat) : [l,r,split m n,r] ∈ family n l r m := by
  by_cases h : r = 27 <;> simp [family,h]

-- A stream saving has to cover the extra compiled reader bytes.
theorem breakEven (oldStream newStream oldReader newReader : Nat) :
    newStream + newReader < oldStream + oldReader ↔
    (newReader : Int) - oldReader < (oldStream : Int) - newStream := by omega

end MinArc.Synthesis

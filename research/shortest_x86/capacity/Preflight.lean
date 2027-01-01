import Std

namespace Preflight
private theorem card {R : Type} [DecidableEq R] (xs ys : List R)
    (h : xs.Nodup) (sub : xs ⊆ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨head,tail⟩ := List.nodup_cons.mp h
    have mem : x ∈ ys := sub (by simp)
    have small := ih (ys.erase x) tail (by
      intro z hz
      have ne : z ≠ x := fun eq => head (eq ▸ hz)
      exact (List.mem_erase_of_ne ne).mpr (sub (by simp [hz])))
    rw [List.length_erase_of_mem mem] at small
    have := List.length_pos_of_mem mem
    simp only [List.length_cons]
    omega


-- A width-d bilinear interface is a sum of d outer products.
-- r may be any subadditive rank bound satisfying these hypotheses.
theorem rankBudget {M : Type} [Add M] [Zero M] (r : M → Nat)
    (zero : r 0 = 0) (sub : ∀ x y, r (x + y) ≤ r x + r y)
    (xs : List M) (one : ∀ x ∈ xs, r x ≤ 1) :
    r xs.sum ≤ xs.length := by
  induction xs with
  | nil => simp [zero]
  | cons x xs ih =>
    have a := one x (by simp)
    have b := ih (fun y hy => one y (by simp [hy]))
    rw [List.sum_cons, List.length_cons]
    have := sub x xs.sum
    omega

-- One scalar state coordinate cannot realize this Hankel minor.
theorem hankel (a b c d : Int) (h : a*d ≠ b*c) :
    ¬ ∃ u v x y : Int, a = u*x ∧ b = u*y ∧ c = v*x ∧ d = v*y := by
  rintro ⟨u,v,x,y,rfl,rfl,rfl,rfl⟩
  exact h (by ac_rfl)

-- Subtracting a reference context removes an affine output bias.
theorem output (u v x y b : Int) :
    (u*x+b) - (v*x+b) = (u-v)*x ∧
    (u*y+b) - (v*y+b) = (u-v)*y := by
  simp only [Int.sub_mul]
  omega

-- Each distinct output row needs a different deterministic state.
theorem memory {S R : Type} [DecidableEq R] (states : List S) (readout : S → R)
    (rows : List R) (distinct : rows.Nodup) (covers : rows ⊆ states.map readout) :
    rows.length ≤ states.length := by
  simpa using card rows (states.map readout) distinct covers

-- A scalar hinge max(0,x-t) bends at only one integer center.
theorem hinge (x t : Int) (h : x ≠ t) :
    max 0 (x-1-t) + max 0 (x+1-t) = 2 * max 0 (x-t) := by omega

theorem expressivity (centers knots : List Int) (unique : centers.Nodup)
    (affineOutside : ∀ i ∈ centers, i ∉ knots → False) :
    centers.length ≤ knots.length :=
  card centers knots unique (fun i hi => by
    apply Classical.byContradiction
    intro hn
    exact affineOutside i hi hn)

theorem mdl (fixed reader payload floor incumbent : Nat)
    (bound : floor ≤ payload) (expensive : incumbent < fixed + reader + floor) :
    incumbent < fixed + reader + payload := by omega

-- Conditional on the contest entries being admissible in the comparison.
theorem witnesses (opt : Nat) (feasible : ∀ n ∈ [561481,513986,511909], opt ≤ n) :
    opt ≤ 511909 := feasible _ (by decide)

-- A common row basis must cover the stacked block. The dimension
-- identity for the intersection is an explicit premise.
theorem sharedBudget (a b joint shared width : Nat)
    (dim : joint + shared = a + b) (covers : joint ≤ width) :
    a + b ≤ width + shared := by omega

-- Exact 99% energy test, after clearing positive denominators.
theorem firstCrossing (e : Nat → Nat) (k : Nat)
    (hit : 100 * e k ≤ e 0) (prior : ∀ i < k, e 0 < 100 * e i) :
    100 * e k ≤ e 0 ∧ ∀ j, 100 * e j ≤ e 0 → k ≤ j := by
  refine ⟨hit, ?_⟩
  intro j hj
  exact Nat.le_of_not_gt fun h => Nat.not_lt_of_ge hj (prior j h)

theorem rankUpgrade (oldModel extra oldStream newStream : Nat) :
    oldModel + extra + newStream < oldModel + oldStream ↔
      extra + newStream < oldStream := by omega

end Preflight

namespace Preflight.Residual

-- A sample stores the preceding MAP mistakes and the next innovation.
abbrev Sample := List Bool × Int

def mass (xs : List Sample) (word : List Bool) : Int :=
  (xs.map fun x => if x.1 = word then x.2 else 0).sum

def block (xs : List Sample) (past future : List Bool) : Int :=
  mass xs (past ++ future)

theorem shift (xs : List Sample) (u v : List Bool) (b : Bool) :
    block xs (u ++ [b]) v = block xs u (b :: v) := by
  simp [block, List.append_assoc]

-- The exact signed score compares the observed count with the sum
-- of the arithmetic coder's odd probability numerators.
def error (p y : Int) := 65536*y - (2*p+1)

theorem calibration (xs : List (Int × Int)) :
    (xs.map fun x => error x.1 x.2).sum =
    65536 * (xs.map Prod.snd).sum - (xs.map fun x => 2*x.1+1).sum := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    unfold error
    omega

theorem validCorrection (p delta : Int) (lo : 0 ≤ p) (hi : p ≤ 32767)
    (small : -min p (32767-p) ≤ delta) (large : delta ≤ min p (32767-p)) :
    0 ≤ p+delta ∧ p+delta ≤ 32767 := by omega

end Preflight.Residual

namespace Preflight.Network

-- State includes activations, adaptive weights and any decoder memory.
variable {S I O : Type}

def run (step : S → I → S) (s : S) (xs : List I) := xs.foldl step s

theorem reachable (step : S → I → S) (inv : S → Prop)
    (closed : ∀ s i, inv s → inv (step s i)) (xs : List I) (s : S) (init : inv s) :
    inv (run step s xs) := by
  induction xs generalizing s with
  | nil => exact init
  | cons i xs ih => exact ih _ (closed s i init)

-- Same readout at every continuation, even after online learning.
theorem equivalent (step : S → I → S) (out : S → O) (rel : S → S → Prop)
    (observe : ∀ a b, rel a b → out a = out b)
    (stable : ∀ a b i, rel a b → rel (step a i) (step b i))
    (xs : List I) (a b : S) (same : rel a b) :
    out (run step a xs) = out (run step b xs) := by
  induction xs generalizing a b with
  | nil => exact observe a b same
  | cons i xs ih => exact ih _ _ (stable a b i same)

-- Equal activation bins alone do not imply equivalence.
def conditional (bin : S → Nat) (k : Nat) (step : S → I → S)
    (out : S → Int) (s : S) (u v : List I) :=
  let h := run step s u
  if bin h = k then out (run step h v) else 0

theorem sameRows (bin : S → Nat) (k : Nat) (step : S → I → S)
    (out : S → Int) (s : S) (u w : List I)
    (same : run step s u = run step s w) :
    conditional bin k step out s u = conditional bin k step out s w := by
  funext v
  simp only [conditional, same]

-- Exact linear realizations only. A rank witness for one gated block
-- constrains the width shared by all bins, not the sum of their ranks.
theorem conditionalWidth {M : Type} [Add M] [Zero M]
    (block : Nat → M) (r : M → Nat) (zero : r 0 = 0)
    (sub : ∀ x y, r (x + y) ≤ r x + r y)
    (parts : Nat → List M) (d k : Nat)
    (realize : ∀ j, block j = (parts j).sum)
    (one : ∀ j, ∀ x ∈ parts j, r x ≤ 1)
    (width : ∀ j, (parts j).length ≤ d) :
    r (block k) ≤ d := by
  rw [realize]
  exact Nat.le_trans (rankBudget r zero sub _ (one k)) (width k)

-- Integer error envelopes with gain num/den and additive rounding noise.
def radius (num den noise initial : Nat) : Nat → Nat
  | 0 => initial
  | n+1 => (num * radius num den noise initial n + den - 1) / den + noise

theorem propagate (e : Nat → Nat) (num den noise initial : Nat)
    (positive : 0 < den) (start : e 0 ≤ initial)
    (step : ∀ i, den * e (i+1) ≤ num * e i + den * noise) (n : Nat) :
    e n ≤ radius num den noise initial n := by
  induction n with
  | zero => exact start
  | succ i ih =>
    rw [radius]
    have h := Nat.le_trans (step i)
      (Nat.add_le_add_right (Nat.mul_le_mul_left num ih) (den * noise))
    have q := Nat.div_add_mod (num * radius num den noise initial i + den - 1) den
    have m := Nat.mod_lt (num * radius num den noise initial i + den - 1) positive
    apply Nat.le_of_mul_le_mul_left _ positive
    rw [Nat.mul_add]
    omega

-- An upper bound on possible stream savings must pay mandatory extra bytes.
theorem insufficient (original candidate overhead gain : Nat)
    (upper : original ≤ candidate + gain) (cost : gain ≤ overhead) :
    original ≤ candidate + overhead := by omega

end Preflight.Network

namespace Preflight

def checkpoints (step : Nat → Bool → Nat) (start : Nat) : Nat → List Nat
  | 0 => [start]
  | n+1 => (checkpoints step start n).flatMap fun s => [step s false, step s true]

theorem paths (step : Nat → Bool → Nat) (start n : Nat) :
    (checkpoints step start n).length = 2^n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [checkpoints, Nat.pow_succ, ← ih]
    generalize checkpoints step start n = xs
    induction xs with
    | nil => rfl
    | cons x xs hx =>
      simp only [List.flatMap_cons, List.length_append, List.length_cons,
        List.length_nil, hx]
      omega

-- At a fixed decoder position, the only new independent observations are
-- the coded bits. Implied decisions and causal features are deterministic.
-- A checkpoint holding m bits has at most 2^min(t,m) distinct states,
-- even though the same state can support many future correct predictions.
theorem retained (t m : Nat) (states : List Nat) (distinct : states.Nodup)
    (step : Nat → Bool → Nat) (start : Nat) (reachable : states ⊆ checkpoints step start t)
    (fits : ∀ s ∈ states, s < 2^m) :
    states.length ≤ 2^(min t m) := by
  have sub : states ⊆ List.range (2^m) := fun s h => List.mem_range.mpr (fits s h)
  have cap : states.length ≤ 2^m := by
    simpa using card _ _ distinct sub
  have obs := card _ _ distinct reachable
  rw [paths] at obs
  rcases Nat.le_total t m with h | h
  · rwa [Nat.min_eq_left h]
  · rwa [Nat.min_eq_right h]

end Preflight

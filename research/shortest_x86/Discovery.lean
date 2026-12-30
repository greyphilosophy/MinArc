import Std

namespace Discovery

-- Within-record search compares an unsplit fit with a finite set of
-- penalized splits. The score may also be used to rank mask candidates.
def best (initial : Nat) : List Nat → Nat
  | [] => initial
  | x :: xs => min x (best initial xs)

theorem selected (a : Nat) (xs : List Nat) :
    best a xs ∈ a :: xs ∧ ∀ x ∈ a :: xs, best a xs ≤ x := by
  induction xs with
  | nil => simp [best]
  | cons y ys ih =>
    rcases ih with ⟨mem,lb⟩
    rw [best]
    constructor
    · by_cases h : y ≤ best a ys
      · simp [Nat.min_eq_left h]
      · rw [Nat.min_eq_right (by omega)]
        simp at mem ⊢
        exact mem.imp_right Or.inr
    · intro x hx
      by_cases h : x = y
      · subst x; exact Nat.min_le_left _ _
      · have m : x ∈ a :: ys := by simpa [h] using hx
        exact Nat.le_trans (Nat.min_le_right _ _) (lb x m)

-- One-cut family. The first half advances in steps of 128 samples.
def pivot (i : Nat) := 64+128*i
theorem exactSplit (n i : Nat) (h : pivot i+64 ≤ n) :
    64 ≤ pivot i ∧ 64 ≤ n-pivot i ∧ pivot i+(n-pivot i)=n := by
  unfold pivot at *
  omega

-- Search the three CDF laws using quantized cumulative masses. Clamping
-- and truncation are abstracted by an ordered integer response.
def boundary (cdf : Nat → Nat) (rank : Nat) := rank + cdf rank

theorem positive (cdf : Nat → Nat) (i : Nat) (h : cdf i ≤ cdf (i+1)) :
    boundary cdf i < boundary cdf (i+1) := by unfold boundary; omega

theorem totalMass (cdf : Nat → Nat) (n : Nat)
    (h : cdf n = 268435456 - n) (b : n ≤ 268435456) :
    boundary cdf n = 268435456 := by unfold boundary; omega

-- Generated neighborhood radii and horizontal shifts in pixels.
def row (j : Fin 4) := if j.val=0 then 8 else 2^(j.val+1)
def shift (j : Fin 4) := if j.val=0 then 8 else 2*(j.val+1)

theorem causalOffsets : ∀ j : Fin 4, shift j < row j * 1728 := by decide

theorem earlier (j : Fin 4) (i k : Nat)
    (valid : row j*1728 - shift j + 16 ≤ i) (hk : k < 16) :
    i-(row j*1728-shift j)-16+k < i := by omega

-- Inverting the target bit leaves the absolute covariance score unchanged.
def score (n x y xy : Int) := (n*xy - x*y).natAbs
theorem complement (n x y xy : Int) : score n x (n-y) (x-xy) = score n x y xy := by
  unfold score
  rw [Int.mul_sub, Int.mul_sub, Int.mul_comm n x]
  have e : x*n - n*xy - (x*n - x*y) = -(n*xy - x*y) := by omega
  rw [e, Int.natAbs_neg]

theorem historyOnly (lag : Fin 64) (i : Nat) (h : i ≥ 8) :
    i - (lag.val/8+1) < i ∧ lag.val/8+1 ≤ 8 := by omega

-- With independent side fits, no other order/decay pair can lower the
-- additive segment score for the same cut. The 24-bit charge is a search
-- heuristic only. Complete executable costs are checked separately.
theorem bestPair (a b : Nat) (ascores bscores : List Nat) (x y : Nat)
    (hx : x ∈ a :: ascores) (hy : y ∈ b :: bscores) :
    best a ascores + best b bscores + 24 ≤ x + y + 24 := by
  have := (selected a ascores).2 x hx
  have := (selected b bscores).2 y hy
  omega

-- A generated bank takes the highest-scoring history bits. An exchange
-- across the cutoff cannot improve the selected aggregate score.
theorem maskExchange (selectedSum kept omitted : Nat)
    (dominates : omitted ≤ kept) (included : kept ≤ selectedSum) :
    selectedSum - kept + omitted ≤ selectedSum := by omega

-- Normalized CDF responses at the three laws. u is a signed fixed-point
-- numerator with denominator d. These rational numerators describe the
-- exact polynomials before rounding to the 28-bit coding table.
def response (law : Fin 3) (u d : Int) : Int × Int :=
  if law.val = 0 then (d+u, 2*d)
  else if law.val = 1 then (2*d^3 + u*(3*d^2-u^2), 4*d^3)
  else (8*d^5 + u*(15*d^4 + u^2*(3*u^2-10*d^2)), 16*d^5)

theorem symmetry (law : Fin 3) (u d : Int) :
    (response law u d).1 + (response law (-u) d).1 = (response law u d).2 := by
  unfold response
  split
  · simp only; omega
  · split <;> simp only [Int.neg_mul, show (-u)^2 = u^2 by simp [Int.pow_succ, Int.neg_mul, Int.mul_neg]] <;> omega

abbrev Run := Nat × Nat × Nat

def validRecord (i : Nat) (record : Nat × List Run) : Bool :=
  let (header, runs) := record
  let len := if i = 24 then 736 else if i%3 = 2 then 320 else 1394
  (header == if i=23 then 28 else 48) &&
  (header + (runs.map Prod.fst).sum == len) &&
  (match runs with
    | [_] => true
    | [a,_] => a.1 % 128 == 64
    | _ => false) &&
  runs.all (fun (n,k,m) => decide (64 ≤ n ∧ k ∈ [6,12,20,28] ∧ m ∈ [16,32,64,128]))

def valid (plan : List (Nat × List Run)) : Bool :=
  (plan.length == 25) && plan.zipIdx.all (fun (r,i) => validRecord i r)

structure Program where
  spatial : Fin 4
  law : Fin 3
  learned : Bool
  masks : Fin 3

def index (p : Program) :=
  18*p.spatial.val + 6*p.law.val + 3*p.learned.toNat + p.masks.val

def atIndex (i : Fin 72) : Program :=
  ⟨⟨i.val/18, by omega⟩, ⟨i.val/6%3, by omega⟩,
   decide (i.val/3%2=1), ⟨i.val%3, by omega⟩⟩

theorem coverage : ∀ i : Fin 72, index (atIndex i) = i.val := by decide

theorem bound (p : Program) : index p < 72 := by
  have b : p.learned.toNat ≤ 1 := by cases p.learned <;> decide
  unfold index
  omega

structure Row where
  id : Nat
  main : Nat
  geo : Nat
  pic : Nat
  reader : Nat
  bootstrap : Nat
  file : Nat

def bytes (r : Row) := r.main + 5702 + r.geo + r.pic + r.reader + r.bootstrap
def realizes (rows : List Row) (p : Program) (n : Nat) :=
  ∃ r ∈ rows, r.id = index p ∧ r.file = n

def check (rows : List Row) (i n previous : Nat) :=
  (rows.map Row.id == List.range 72) && decide (n ≤ previous ∧ i < 72) &&
  rows.all (fun r => decide (r.file = bytes r ∧ n ≤ r.file ∧ (r.id = i → r.file = n)))

theorem minimum (rows : List Row) (i n previous : Nat) (ok : check rows i n previous = true) :
    n ≤ previous ∧ (∃ p, realizes rows p n) ∧
    (∀ p, ∃ c, realizes rows p c) ∧ (∀ p c, realizes rows p c → n ≤ c) := by
  simp only [check,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  obtain ⟨⟨ids,hprev,hi⟩,valid⟩ := ok
  have present (p : Program) : ∃ r ∈ rows, r.id = index p := by
    have m := List.mem_range.mpr (bound p)
    rw [← ids] at m
    exact List.mem_map.mp m
  let w := atIndex ⟨i,hi⟩
  obtain ⟨r,hr,hk⟩ := present w
  refine ⟨hprev,⟨w,r,hr,hk,(valid r hr).2.2 (hk.trans (coverage ⟨i,hi⟩))⟩,?_,?_⟩
  · intro p
    obtain ⟨a,ha,he⟩ := present p
    exact ⟨_,a,ha,he,rfl⟩
  · rintro p c ⟨a,ha,_,rfl⟩
    exact (valid a ha).2.1

end Discovery

import proofs.SFX

/- Finite, exact specializations for the Calgary prefix portfolio.
   No spectral approximation is assumed to bound an encoded length. -/
namespace MinArc.Dequant

namespace SQ

abbrev Row := List Int
def query (r : Row) (j : Nat) : Int := r[j]?.getD 0
def mass : Row → Nat
  | [] => 0
  | x::xs => x.natAbs*x.natAbs + mass xs

theorem zeroRow (r : Row) (h : mass r = 0) (j : Nat) : query r j = 0 := by
  induction r generalizing j with
  | nil => simp [query]
  | cons x xs ih =>
    simp [mass] at h
    cases j with
    | zero =>
      have hz : x = 0 := by
        apply Classical.byContradiction
        intro hn
        have a : 0 < x.natAbs := by omega
        have b := Nat.mul_pos a a
        omega
      simp [query,hz]
    | succ j => exact ih h.2 j

-- Cross-multiplied unbiasedness. Under ticket sampling, a sampled row's
-- outer product is rescaled by total / row mass. Zero rows contribute zero.
def gram (r : Row) (j k : Nat) := query r j * query r k
theorem gramNumerator (r : Row) (total j k : Nat) :
    (if mass r = 0 then (0 : Int) else (total : Int) * gram r j k) =
      (total : Int) * gram r j k := by
  split
  · rename_i h
    simp [gram, zeroRow r h]
  · rfl

def weights (a : List Row) := a.map mass

def select : List Nat → Nat → Option Nat
  | [], _ => none
  | w::ws, t => if t < w then some 0 else (select ws (t-w)).map Nat.succ

-- Exact half-open CDF interval, including zero masses and repeated endpoints.
theorem ticket (ws : List Nat) (i w t : Nat) (h : ws[i]? = some w) :
    select ws t = some i ↔
      (ws.take i).sum ≤ t ∧ t < (ws.take i).sum + w := by
  induction ws generalizing i t with
  | nil => simp at h
  | cons a ws ih =>
    cases i with
    | zero =>
      simp at h
      subst w
      by_cases ht : t < a
      · simp [select,ht]
      · simp [select,ht]
    | succ i =>
      simp only [List.getElem?_cons_succ] at h
      by_cases ht : t < a
      · simp [select,ht]
        omega
      · have step := ih i (t-a) h
        simp only [select,if_neg ht,List.take_succ_cons,List.sum_cons]
        rw [show ((select ws (t-a)).map Nat.succ = some (i+1)) ↔
            select ws (t-a) = some i by cases select ws (t-a) <;> simp]
        rw [step]
        omega

theorem noSample (ws : List Nat) (t : Nat) :
    select ws t = none ↔ ws.sum ≤ t := by
  induction ws generalizing t with
  | nil => simp [select]
  | cons w ws ih =>
    by_cases ht : t < w
    · simp [select, ht]
      omega
    · simp [select, ht, ih]
      omega

-- Building the squared norms reads each matrix entry once. The code builds
-- a CDF once and uses binary search. No unit-cost data structure is assumed.
def reads : List Row → Nat
  | [] => 0
  | r::rs => r.length + reads rs
theorem buildReads (a : List Row) (d : Nat) (h : ∀ r ∈ a, r.length = d) :
    reads a = a.length * d := by
  induction a with
  | nil => simp [reads]
  | cons r rs ih =>
    simp at h
    simp [reads, h.1, ih h.2, Nat.add_mul, Nat.add_comm]

end SQ

namespace Rank
-- A header matrix over bytes. U selects rows using a transmitted pivot,
-- V is the anchor with that pivot cleared. No independent template is sent.
abbrev Matrix := Nat → Nat → Nat
structure Basis where
  anchor : Nat
  pivot : Nat

def gate (b : Basis) (x : Matrix) (i : Nat) : Nat :=
  if b.anchor < i ∧ x i b.pivot = x b.anchor b.pivot then 1 else 0
def template (b : Basis) (x : Matrix) (j : Nat) :=
  if j = b.pivot then 0 else x b.anchor j
def prediction (b : Basis) (x : Matrix) (i j : Nat) :=
  gate b x i * template b x j
def residual (b : Basis) (x : Matrix) : Matrix :=
  fun i j => (x i j + 256 - prediction b x i j) % 256
def restore (b : Basis) (r : Matrix) : Matrix :=
  fun i j => (r i j + prediction b r i j) % 256

theorem anchorPreserved (b : Basis) (x : Matrix) (hx : ∀ i j, x i j < 256) (j : Nat) :
    residual b x b.anchor j = x b.anchor j := by
  simp [residual, prediction, gate]
  have := hx b.anchor j
  omega

theorem pivotPreserved (b : Basis) (x : Matrix) (hx : ∀ i j, x i j < 256) (i : Nat) :
    residual b x i b.pivot = x i b.pivot := by
  simp [residual, prediction, template]
  have := hx i b.pivot
  omega

theorem samePredictor (b : Basis) (x : Matrix) (hx : ∀ i j, x i j < 256) :
    prediction b (residual b x) = prediction b x := by
  funext i j
  simp only [prediction,gate,template,pivotPreserved b x hx,anchorPreserved b x hx]

theorem exact (b : Basis) (x : Matrix) (hx : ∀ i j, x i j < 256) :
    restore b (residual b x) = x := by
  funext i j
  unfold restore
  rw [samePredictor b x hx]
  have hi := hx i j
  have hp : prediction b x i j < 256 := by
    have := hx b.anchor j
    unfold prediction gate template
    split <;> split <;> simp_all
  unfold residual
  omega

-- Native inverse adds a full row and immediately restores its pivot.
theorem rollbackPivot (tag : Nat) (h : tag < 256) :
    ((tag + tag) % 256 + 256 - tag) % 256 = tag := by omega
end Rank

namespace Walsh
-- A Walsh character is a rank-one tensor product over binary axes.
-- The list contains the selected history bits at one time step.
def sign (b : Bool) : Int := if b then -1 else 1
def contract : List Bool → Int
  | [] => 1
  | b::bs => sign b * contract bs
def parity : List Bool → Bool
  | [] => false
  | b::bs => b ^^ parity bs

theorem character (bs : List Bool) : contract bs = sign (parity bs) := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    simp only [contract,parity,ih]
    cases b <;> cases parity bs <;> decide

-- The two child contractions form a bond of dimension one.
theorem factor (a b : List Bool) : contract (a ++ b) = contract a * contract b := by
  induction a with
  | nil => simp [contract]
  | cons x xs ih => simp [contract,ih,Int.mul_assoc]

theorem gauge (a b : List Bool) :
    (-contract a) * (-contract b) = contract (a ++ b) := by
  rw [Int.neg_mul_neg, factor]

theorem interchange (as bs : List Bool) : contract (as ++ bs) = contract (bs ++ as) := by
  rw [factor, factor, Int.mul_comm]

theorem popcount (xs : List Bool) : parity xs = decide (xs.count true % 2 = 1) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    cases x
    · simp [parity,ih]
    · have aux (n : Nat) : (!decide (n % 2 = 1)) = decide ((n+1) % 2 = 1) := by
        by_cases h : n%2 = 1
        · have q : (n+1)%2 ≠ 1 := by omega
          simp [h,q]
        · have q : (n+1)%2 = 1 := by omega
          simp [h,q]
      simp [parity,ih,aux]

def butterfly (x y : Int) := (x+y, x-y)
theorem exactButterfly (x y : Int) :
    butterfly (butterfly x y).1 (butterfly x y).2 = (2*x, 2*y) := by
  simp [butterfly]
  constructor <;> omega

-- One stage of the correlation transform, separated by a history bit.
theorem spectralStep (x y : Int) (b : Bool) :
    x + sign b * y = if b then (butterfly x y).2 else (butterfly x y).1 := by
  cases b <;> simp [sign,butterfly] <;> omega

-- The selected feature is computed before the target bit is observed.
def step (history : List Bool) (next : Bool) := (parity history, next :: history)
theorem causal (history : List Bool) (x y : Bool) :
    (step history x).1 = (step history y).1 := rfl
end Walsh

-- A cheap representative and any provably dominated alternatives suffice.
theorem reduce {P Q : Type} (all : List P) (keep : List Q)
    (cost : P → Nat) (price : Q → Nat) (rep : P → Q)
    (cover : ∀ x ∈ all, rep x ∈ keep)
    (bound : ∀ x ∈ all, price (rep x) ≤ cost x)
    (w : Q) (best : ∀ y ∈ keep, price w ≤ price y) :
    ∀ x ∈ all, price w ≤ cost x :=
  fun x hx => Nat.le_trans (best _ (cover x hx)) (bound x hx)

theorem keepControl (prior reader payload : Nat) :
    min prior (reader+payload) ≤ prior ∧
    (min prior (reader+payload) < prior ↔ reader+payload < prior) :=
  MinArc.SFX.extend prior reader payload

#print axioms SQ.ticket
#print axioms Rank.exact
#print axioms Walsh.character
#print axioms Walsh.gauge
#print axioms reduce
end MinArc.Dequant

namespace MinArc.Dequant
namespace SQ
-- Exact ticket-weighted Gram equality. Each ticket at a positive-mass row
-- contributes (total * gram) / mass as a rational number. We keep the common
-- scale explicit, including for a zero matrix, without rounding any divisions.
def sumInt : List Int → Int
  | [] => 0
  | a::as => a + sumInt as

def weighted (d total : Nat) (r : Row) (j k : Nat) : Int :=
  ((mass r * (d / mass r) * total : Nat) : Int) * gram r j k

theorem unbiased (a : List Row) (d total j k : Nat)
    (den : ∀ r ∈ a, mass r ≠ 0 → mass r ∣ d) :
    sumInt (a.map (fun r => weighted d total r j k)) =
      ((d * total : Nat) : Int) * sumInt (a.map (fun r => gram r j k)) := by
  induction a with
  | nil => simp [sumInt]
  | cons r rs ih =>
    simp only [List.map_cons,sumInt, Int.mul_add]
    rw [ih (fun s hs => den s (List.mem_cons_of_mem _ hs))]
    unfold weighted
    by_cases hz : mass r = 0
    · simp [gram, zeroRow r hz]
    · rw [Nat.mul_div_cancel' (den r (by simp) hz)]

end SQ

structure Quote where
  id : Nat
  reader : Nat
  packed : Nat
deriving DecidableEq, Repr
def cost (r : Quote) := r.reader + r.packed + 497061 + 37781 + 5702 + 18275

-- Encoding of (header, history feature, rate). 126 is the original image.
def index (h f r : Nat) := h*42 + f*3 + r
theorem indexRange {h f r : Nat} (a : h < 3) (b : f < 14) (c : r < 3) :
    index h f r < 126 := by unfold index; omega

theorem uniqueKey {h f r h' f' r' : Nat}
    (a : f < 14) (b : r < 3) (c : f' < 14) (d : r' < 3)
    (e : index h f r = index h' f' r') :
    h = h' ∧ f = f' ∧ r = r' := by unfold index at e; omega

-- Distinct contractions become the same opcode and mask. This theorem covers
-- either orientation and either sign of an internal real dimension-one bond.
def tensor (a b : List Bool) (flip swap : Bool) : Int :=
  let l := if flip then -Walsh.contract a else Walsh.contract a
  let r := if flip then -Walsh.contract b else Walsh.contract b
  if swap then r*l else l*r

theorem canonical (a b : List Bool) (flip swap : Bool) :
    tensor a b flip swap = Walsh.sign (decide ((a ++ b).count true % 2 = 1)) := by
  rw [← Walsh.popcount, ← Walsh.character, Walsh.factor]
  cases flip <;> cases swap <;> simp [tensor,Int.neg_mul_neg,Int.mul_comm]

def audit (rows : List Quote) (winner : Quote) : Bool :=
  decide (rows.map Quote.id = List.range 127) &&
  decide (winner ∈ rows) &&
  rows.all (fun r => decide (cost winner ≤ cost r))

theorem finiteMinimum {rows : List Quote} {w : Quote} (ok : audit rows w = true) :
    w ∈ rows ∧ (∀ r ∈ rows, cost w ≤ cost r) ∧
    ∀ id < 127, ∃ r ∈ rows, r.id = id := by
  simp only [audit,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true] at ok
  refine ⟨ok.1.2,ok.2,?_⟩
  intro i hi
  have a : i ∈ rows.map Quote.id := by rw [ok.1.1]; exact List.mem_range.mpr hi
  exact List.mem_map.mp a

-- Measuring and testing are external obligations. No recovery premise for
-- a losing row is needed to establish the bound for the recovered winner.
theorem actualMinimum {rows : List Quote} {w : Quote} (ok : audit rows w = true)
    (size : Nat → Nat) (recovers : Nat → Prop)
    (measured : ∀ r ∈ rows, size r.id = cost r)
    (tested : recovers w.id) :
    recovers w.id ∧ size w.id = cost w ∧ ∀ i < 127, size w.id ≤ size i := by
  obtain ⟨hw,best,covers⟩ := finiteMinimum ok
  refine ⟨tested,measured w hw,?_⟩
  intro i hi
  obtain ⟨r,hr,rfl⟩ := covers i hi
  rw [measured w hw, measured r hr]
  exact best r hr

#print axioms canonical
#print axioms SQ.unbiased
#print axioms actualMinimum
end MinArc.Dequant

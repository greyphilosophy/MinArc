import Std

namespace MinArc.NeuralOrder

structure Span where
  start : Nat
  stop : Nat
  reset : Bool
  deriving DecidableEq

def cover : Nat → Nat → List Span → Bool
  | lo, hi, [] => lo == hi
  | lo, hi, r::rs =>
    lo == r.start && decide (lo < r.stop) && cover r.stop hi rs

def positions (r : Span) := List.range' r.start (r.stop-r.start)

theorem contiguous (lo hi : Nat) (rs : List Span) (ok : cover lo hi rs = true) :
    lo ≤ hi ∧ rs.flatMap positions = List.range' lo (hi-lo) := by
  induction rs generalizing lo with
  | nil =>
    simp [cover] at ok
    subst lo
    simp
  | cons r rs ih =>
    simp only [cover,Bool.and_eq_true,beq_iff_eq,decide_eq_true_eq] at ok
    obtain ⟨⟨e,lt⟩,tail⟩ := ok
    obtain ⟨le,eq⟩ := ih _ tail
    refine ⟨by omega,?_⟩
    rw [List.flatMap_cons,eq,positions,← e]
    have h := List.range'_append_1 (s:=lo) (m:=r.stop-lo) (n:=hi-r.stop)
    rw [show lo + (r.stop-lo) = r.stop by omega,
        show r.stop-lo+(hi-r.stop) = hi-lo by omega] at h
    exact h

-- All original byte positions are visited once, independently of reset flags.
theorem destination (n : Nat) (source wire : List Span)
    (ok : cover 0 n source = true) (reorder : wire.Perm source) :
    (wire.flatMap positions).Perm (List.range n) := by
  have eq := (contiguous 0 n source ok).2
  rw [Nat.sub_zero, ← List.range_eq_range'] at eq
  rw [← eq, List.flatMap_def,List.flatMap_def]
  exact (reorder.map positions).flatten

-- A deterministic codec step is applied only after both sides agree on the
-- boundary action. This abstraction includes predictor and arithmetic state.
def advance {S : Type} (clear : S → S) (step : S → Span → S)
    (state : S) (r : Span) := step (if r.reset then clear state else state) r

theorem synchronized {S : Type} (clear : S → S) (write read : S → Span → S)
    (inverse : ∀ s r, write s r = read s r) (s : S) (rs : List Span) :
    rs.foldl (advance clear write) s = rs.foldl (advance clear read) s := by
  rw [show write = read from funext fun x => funext (inverse x)]

-- Signed benefit can be negative; the executable comparison remains exact.
theorem resetRule (cold warm threshold : Nat) :
    ((cold : Int) - warm ≤ threshold) ↔ cold ≤ warm + threshold := by omega

structure Row where
  mode : Nat
  wire : List Span
  canonical : List Span
  packet : Nat
  reader : Nat
  builds : List Nat

def Row.size (r : Row) := r.packet + r.reader

def valid (n : Nat) (r : Row) : Bool :=
  cover 0 n r.canonical && (decide (r.wire.Perm r.canonical) && (
  decide (r.mode ≤ 2) && !(r.wire.head?.map Span.reset).getD false &&
  (r.mode != 0 || r.wire.all fun x => !x.reset) &&
  r.builds.length == 3 && r.packet > 0 && r.reader > 0 &&
  r.builds.contains r.size && r.builds.all (r.size ≤ ·)))

theorem restorePositions (n : Nat) (r : Row) (h : valid n r = true) :
    (r.wire.flatMap positions).Perm (List.range n) := by
  simp only [valid, Bool.and_eq_true,decide_eq_true_eq] at h
  exact destination n r.canonical r.wire h.1 h.2.1

def certified (n : Nat) (rows : List Row) (best : Row) : Prop :=
  (rows.map Row.mode = [0,0,0,1,2,2,2,2,0,2] ∨
   rows.map Row.mode = [0,0,0,1,2,2,2,2,0,2,0,2]) ∧
  rows.all (valid n) = true ∧
  (best.size,best.wire,best.mode) ∈ rows.map (fun r => (r.size,r.wire,r.mode)) ∧
  rows.all (fun r => r.builds.all (best.size ≤ ·)) = true

theorem minimum (n rows best) (h : certified n rows best)
    (r : Row) (mem : r ∈ rows) (size : Nat) (measured : size ∈ r.builds) :
    best.size ≤ size :=
  of_decide_eq_true (List.all_eq_true.mp (List.all_eq_true.mp h.2.2.2 r mem) size measured)

-- A change in ordering can change both stream and schedule size.
theorem wins (x y : Row) :
    x.size < y.size ↔
      (x.reader : Int) - y.reader < (y.packet : Int) - x.packet := by
  unfold Row.size
  omega

theorem coveredMenu (n rows best) (h : certified n rows best)
    (r : Row) (mem : r ∈ rows) :
    (r.wire.flatMap positions).Perm (List.range n) :=
  restorePositions n r (List.all_eq_true.mp h.2.1 r mem)

end MinArc.NeuralOrder

import Std

namespace MinArc.TierWidths

structure Plan where
  hot : Nat
  warm : Nat
  a : Nat
  b : Nat
  c : Nat
deriving DecidableEq, Repr

def grid : List Plan :=
  [128,512].flatMap fun h => [1024,4096].flatMap fun w =>
  [32,64].flatMap fun a => [80,128].flatMap fun b =>
  [64,256].map fun c => ⟨h,w,a,b,c⟩

def width (p : Plan) (r : Nat) :=
  if r < p.hot then p.a else if r < p.hot+p.warm then p.b else p.c

def capacity (p : Plan) := max p.a (max p.b p.c)

def valid (p : Plan) : Bool :=
  decide (0 < p.hot ∧ 0 < p.warm ∧ p.hot+p.warm < 22000 ∧
    0 < p.a ∧ 0 < p.b ∧ 0 < p.c ∧ capacity p ≤ 512)

theorem grid_checked : grid.length = 32 ∧ grid.Nodup ∧ grid.all valid = true ∧
    (⟨128,1024,64,128,256⟩ : Plan) ∈ grid := by decide

theorem bounds (p : Plan) (hp : p ∈ grid) (r : Nat) :
    0 < width p r ∧ width p r ≤ capacity p ∧ capacity p ≤ 512 := by
  have hv := List.all_eq_true.mp grid_checked.2.2.1 p hp
  simp [valid, capacity] at hv
  unfold width capacity
  (repeat' split) <;> omega

theorem partition (p : Plan) (hp : p ∈ grid) :
    p.hot + p.warm + (22000 - (p.hot+p.warm)) = 22000 := by
  have hv := List.all_eq_true.mp grid_checked.2.2.1 p hp
  simp [valid] at hv
  omega

-- A new slot starts at the old resident count. A replacement inherits
-- its victim's rank. Both then use the same move-to-front permutation.
def move (pivot r : Nat) :=
  if r = pivot then 0 else if r < pivot then r+1 else r

theorem move_in_range {n pivot r : Nat} (hp : pivot < n) (hr : r < n) :
    move pivot r < n := by unfold move; (repeat' split) <;> omega

theorem move_injective (pivot i j : Nat) (h : move pivot i = move pivot j) :
    i = j := by unfold move at h; (repeat' split at h) <;> omega

theorem activate (p : Plan) (hp : p ∈ grid) (pivot : Nat) :
    width p (move pivot pivot) = p.a := by
  have hv := List.all_eq_true.mp grid_checked.2.2.1 p hp
  simp [valid] at hv
  simp [move, width, hv.1]

-- A measured stream is a candidate for a strict standalone improvement
-- only if its packed reader fits this inequality.
theorem strict_budget (main packed : Nat) :
    main + packed + 61369 < 569115 ↔ main + packed ≤ 507745 := by omega

theorem price_minimum (main reader : Plan → Nat) (winner : Plan)
    (hw : winner ∈ grid)
    (check : grid.all (fun p => decide
      (main winner + reader winner ≤ main p + reader p)) = true) :
    winner ∈ grid ∧ ∀ p ∈ grid,
      main winner + reader winner + 61369 ≤ main p + reader p + 61369 := by
  refine ⟨hw, ?_⟩
  intro p hp
  exact Nat.add_le_add_right (of_decide_eq_true (List.all_eq_true.mp check p hp)) _

end MinArc.TierWidths

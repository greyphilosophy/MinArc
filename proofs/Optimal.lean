import Std

namespace MinArc

-- Vertices index file boundaries. Each edge includes the 40-byte frame.
structure Edge where
  src : Nat
  dst : Nat
  bytes : Nat
  deriving DecidableEq, Repr

inductive Plan (edges : List Edge) : Nat → Nat → Prop where
  | start : Plan edges 0 48
  | append {e : Edge} {c : Nat} :
      Plan edges e.src c → e ∈ edges → Plan edges e.dst (c + e.bytes)

def price (p : List Nat) (i : Nat) := p[i]?.getD 0

def feasible (edges : List Edge) (p : List Nat) : Bool :=
  edges.all fun e => decide (price p e.dst ≤ price p e.src + e.bytes)

theorem lowerBound {edges : List Edge} {p : List Nat}
    (first : price p 0 = 48) (ok : feasible edges p = true)
    {i c : Nat} (path : Plan edges i c) : price p i ≤ c := by
  induction path with
  | start => exact Nat.le_of_eq first
  | @append e c _ mem ih =>
    have h : price p e.dst ≤ price p e.src + e.bytes :=
      of_decide_eq_true (List.all_eq_true.mp ok e mem)
    exact Nat.le_trans h (Nat.add_le_add_right ih _)

def follows (edges : List Edge) : List Edge → Nat → Nat → Nat → Nat → Bool
  | [], i, c, last, size => decide (i = last ∧ c = size)
  | e :: es, i, c, last, size =>
    decide (e.src = i ∧ e ∈ edges) && follows edges es e.dst (c + e.bytes) last size

theorem attained {edges route : List Edge} {i c last size : Nat}
    (here : Plan edges i c) (ok : follows edges route i c last size = true) :
    Plan edges last size := by
  induction route generalizing i c with
  | nil =>
    simp [follows] at ok
    obtain ⟨rfl, rfl⟩ := ok
    exact here
  | cons e es ih =>
    simp only [follows, Bool.and_eq_true, decide_eq_true_eq] at ok
    obtain ⟨⟨rfl, mem⟩, rest⟩ := ok
    exact ih (.append here mem) rest

def Optimal (edges : List Edge) (last size : Nat) : Prop :=
  Plan edges last size ∧ ∀ c, Plan edges last c → size ≤ c

theorem certify (edges route : List Edge) (p : List Nat) (last size : Nat)
    (first : price p 0 = 48) (ok : feasible edges p = true)
    (endPrice : price p last = size)
    (path : follows edges route 0 48 last size = true) :
    Optimal edges last size := by
  refine ⟨attained .start path, fun c plan => ?_⟩
  exact endPrice ▸ lowerBound first ok plan

end MinArc

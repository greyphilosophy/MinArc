import Recursive
namespace Recursive

-- A tree groups settings by their common mask changes and then by rate.
-- Costs are lower bounds on packed bytes, before either reader layout.
inductive Region where
  | leaf (k : Key)
  | fork (a b : Region)

def branch : Nat → Nat → Region
  | 0, i => .leaf (Fin.ofNat' 128 i)
  | d+1, i => .fork (branch d i) (branch d (i + 2^d))

def Region.keys : Region → List Key
  | .leaf k => [k]
  | .fork a b => a.keys ++ b.keys

def root := branch 7 0
set_option maxRecDepth 4096 in
theorem covers (k : Key) : k ∈ root.keys := by
  have eq : root.keys = List.finRange 128 := by decide
  rw [eq]
  have h := List.getElem_mem (show k.val < (List.finRange 128).length by simp)
  simpa using h

def Region.lower (cost : Key → Nat) : Region → Nat
  | .leaf k => cost k
  | .fork a b => min (a.lower cost) (b.lower cost)

theorem validFloor (f : Key → Nat) (k : Key) (t : Region) (h : k ∈ t.keys) :
    t.lower f ≤ f k := by
  induction t with
  | leaf j => simp [Region.keys] at h; simp [Region.lower, h]
  | fork a b ia ib =>
    simp [Region.keys] at h
    cases h with
    | inl x => exact Nat.le_trans (Nat.min_le_left _ _) (ia x)
    | inr x => exact Nat.le_trans (Nat.min_le_right _ _) (ib x)

-- Discover a cut where possible. Otherwise split until a concrete
-- counterexample candidate remains. Zero is the bound on an unseen key.
def refineAt (f : Key → Nat) (target : Nat) : Region → List Key
  | .leaf k => if target ≤ f k then [] else [k]
  | .fork a b => if target ≤ min (a.lower f) (b.lower f) then []
      else refineAt f target a ++ refineAt f target b

theorem necessary (f : Key → Nat) (target : Nat) (k : Key) (t : Region)
    (h : k ∈ t.keys) (improves : f k < target) : k ∈ refineAt f target t := by
  have low := Nat.lt_of_le_of_lt (validFloor f k t h) improves
  induction t with
  | leaf j =>
    simp [Region.keys] at h
    subst j
    simp [refineAt, Nat.not_le_of_lt improves]
  | fork a b ia ib =>
    simp only [Region.lower] at low
    rw [refineAt, if_neg (Nat.not_le_of_lt low)]
    simp only [Region.keys, List.mem_append] at h
    exact List.mem_append.mpr (h.imp
      (fun x => ia x (Nat.lt_of_le_of_lt (validFloor f k a x) improves))
      (fun x => ib x (Nat.lt_of_le_of_lt (validFloor f k b x) improves)))

theorem certified (prices f : Key → Nat) (w : Key) (n : Nat)
    (lower : ∀ k, f k ≤ prices k) (exactWin : prices w = n)
    (closed : refineAt f n root = []) :
    ∀ p, charge prices (canonical w) ≤ charge prices p := by
  intro p
  have bound : n ≤ f (normalize p) := by
    apply Nat.le_of_not_gt
    intro bad
    have mem := necessary f n _ root (covers (normalize p)) bad
    simp [closed] at mem
  unfold charge
  rw [reachable, exactWin]
  have h := lower (normalize p)
  have small : expanded (canonical w) = false := plain 7 w
  rw [small]
  simp only [Bool.false_eq_true, ↓reduceIte]
  omega

theorem counterexample (prices : Key → Nat) (a b : Recipe)
    (valid : Recipe → Prop) (v : valid b) (better : charge prices b < charge prices a) :
    ¬ (∀ p, valid p → charge prices a ≤ charge prices p) :=
  fun minimal => Nat.not_le_of_lt better (minimal b v)

theorem committed (sent rest target : Nat) (cut : target ≤ sent) :
    target ≤ sent + rest := Nat.le_trans cut (Nat.le_add_right _ _)

example : refineAt (fun _ => 0) 1 (.leaf 7) = [7] := by decide
example : refineAt (fun _ => 1) 1 (.leaf 7) = [] := by decide

end Recursive

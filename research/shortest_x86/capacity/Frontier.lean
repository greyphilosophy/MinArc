import Std

namespace MinArc.Frontier

def counts : List Nat := [32,48,64,96,128]
def rates : List Nat := [6,9,12]
def capacities : List Nat := [768,1536]

def grid := counts.flatMap fun k =>
  ((capacities.map (· / k)) ++ [27]).flatMap fun w =>
    rates.map fun r => [1,k,w,r]

theorem aligned : counts.all (fun k =>
    capacities.all (fun c => k * (c / k) == c)) = true := by decide

theorem increasing (k j : Nat) (h : k < j) : k * 27 < j * 27 := by omega

theorem completeGrid : grid.length = 45 ∧ grid.Nodup := by decide

-- Each recorded cell contains three learning rates, each priced under
-- the same three reader builds. Global and cell minima use full ELFs.
def cell (prices : List Nat) (i : Nat) := (prices.drop (3*i)).take 3

def validCell (prices : List Nat) (i : Nat) : Bool :=
  let xs := cell prices i
  xs.length == 3 && match xs.min? with
    | none => false
    | some n => xs.contains n && xs.all (fun cost => n ≤ cost)

theorem cellMinimum (prices : List Nat) (i : Nat)
    (h : validCell prices i = true) :
    ∃ n ∈ cell prices i, ∀ cost ∈ cell prices i, n ≤ cost := by
  simp only [validCell, Bool.and_eq_true] at h
  have q := h.2
  split at q
  · contradiction
  · rename_i n _
    simp only [Bool.and_eq_true, List.contains_iff_mem, List.all_eq_true,
      decide_eq_true_eq] at q
    exact ⟨n,q.1,q.2⟩

end MinArc.Frontier

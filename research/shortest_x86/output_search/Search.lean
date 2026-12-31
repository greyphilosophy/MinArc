import Std

namespace OutputSearch

abbrev Bytes := List UInt8

-- Copy one byte at a time, so distance < length permits overlap.
def copy (s : Bytes) (dist : Nat) : Nat → Bytes
  | 0 => s
  | n+1 => copy (s ++ [s[s.length - dist]!]) dist n

inductive Op where
  | literal (xs : Bytes)
  | affine (start step : UInt8) (n : Nat)
  | reuse (dist n : Nat)

def emit (s : Bytes) : Op → Bytes
  | .literal xs => s ++ xs
  | .affine a d n => s ++ (List.range n).map (fun i => a + d * UInt8.ofNat i)
  | .reuse d n => copy s d n

def price : Op → Nat
  | .literal xs => xs.length + 1
  | .affine .. => 3
  | .reuse .. => 4

def run (s : Bytes) (p : List Op) := p.foldl emit s

-- Output-directed search only admits edges producing the requested next prefix.
inductive Matches : Bytes → List Op → Bytes → Prop where
  | done (s) : Matches s [] s
  | step {s t u op p} : emit s op = t → Matches t p u → Matches s (op::p) u

theorem reconstruct {s t p} (h : Matches s p t) : run s p = t := by
  induction h with
  | done => rfl
  | step h _ ih => simp [run, h] at ih ⊢; exact ih

-- Backward acceptance leaves the prefix state unspecified.
theorem meet (s t : Bytes) (p q : List Op) :
    run s (p ++ q) = t ↔ ∃ mid, run s p = mid ∧ run mid q = t := by
  simp [run, List.foldl_append]

-- The suffix can be reused with any cheaper producer of the same state.
def cost (p : List Op) := (p.map price).sum

theorem costAdd (a b : List Op) : cost (a ++ b) = cost a + cost b := by
  induction a with
  | nil => simp [cost]
  | cons x xs ih =>
    simp [cost] at ih ⊢
    omega

theorem share (s : Bytes) (a b q : List Op)
    (eq : run s a = run s b) (le : cost a ≤ cost b) :
    run s (a ++ q) = run s (b ++ q) ∧ cost (a ++ q) ≤ cost (b ++ q) := by
  constructor
  · unfold run at *
    rw [List.foldl_append, List.foldl_append, eq]
  · rw [costAdd, costAdd]
    exact Nat.add_le_add_right le _

-- A random walk can accept any proposal without sacrificing its best price.
def retain (best : Nat) (walk : List Nat) := walk.foldl min best

theorem retained (best : Nat) (walk : List Nat) :
    retain best walk ≤ best ∧ ∀ n ∈ walk, retain best walk ≤ n := by
  induction walk generalizing best with
  | nil => simp [retain]
  | cons x xs ih =>
    obtain ⟨h, rest⟩ := ih (min best x)
    exact ⟨Nat.le_trans h (Nat.min_le_left _ _), by
      intro n hn
      rcases List.mem_cons.mp hn with rfl | tail
      · exact Nat.le_trans h (Nat.min_le_right _ _)
      · exact rest n tail⟩

-- Extend a certificate as unresolved families acquire lower bounds.
def Closed (winner : Nat) (prices : List Nat) := ∀ n ∈ prices, winner ≤ n

theorem extend {w bound : Nat} {old new : List Nat}
    (done : Closed w old) (le : w ≤ bound) (lower : Closed bound new) :
    Closed w (old ++ new) := by
  intro n hn
  rcases List.mem_append.mp hn with h | h
  · exact done n h
  · exact Nat.le_trans le (lower n h)

def direct : List Nat := [3166166+4450, 2742972+4468, 1751717+4483, 1742777+4503]
def cuts : List Nat := [0,1,6,11,13,14]
def layouts := cuts.map (571314 - ·)

theorem calgary :
    1747280 ∈ direct ∧ Closed 1747280 direct ∧
    571300 ∈ layouts ∧ Closed 571300 (layouts ++ direct) := by
  unfold Closed layouts cuts direct
  simp

end OutputSearch

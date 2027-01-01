import proofs.NetworkCodec

namespace MinArc.Network.Families
open Term Packet

-- Shared signed bit history, one disjoint weight vector per head.
-- Slot zero in memory is a constant bias feature after the first bit.
-- Each head updates from its own clipped score and an independent rate.
def signedBit := pair .sub (pair .mul (lit 2) (slot 0)) (lit 1)

def clip (x : Term) :=
  pair .sub (pair .sub (relu (pair .add x (lit 1)))
    (relu (pair .sub x (lit 1)))) (lit 1)

theorem clipped (x : Term) (v : Vec) :
    (clip x).run v = max (-1) (min 1 (x.run v)) := by
  simp [clip, Term.run, Op.apply]; omega

def history (count width : Nat) :=
  (List.range width).map fun i =>
    if i = 0 then lit 1 else if i = 1 then signedBit else slot (count+i)

def row (count width j : Nat) (rate : Int) :=
  let offset := 1 + count
  let err := pair .sub signedBit (clip (slot (1+j)))
  (List.range width).map fun i =>
    gradient (slot (offset+width+j*width+i)) (lit rate) (slot (offset+i)) err

def weights (count width : Nat) (rate : Nat → Int) :=
  (List.range count).flatMap fun j => row count width j (rate j)

theorem weightCount (count width : Nat) (rate : Nat → Int) :
    (weights count width rate).length = count * width := by
  suffices h : ∀ k, ((List.range k).flatMap fun j =>
      row count width j (rate j)).length = k * width from h count
  intro k
  induction k with
  | zero => simp
  | succ k ih =>
    rw [List.range_succ, List.flatMap_append, List.length_append, ih]
    simp [row, Nat.succ_mul]

def shared (count width : Nat) (rate : Nat → Int) : Net :=
  ⟨[], bank count width,
    dot (lit 0) ((List.range count).map fun j => (lit 1, clip (slot j))),
    history count width ++ weights count width rate⟩

theorem sharedShape (count width : Nat) (rate : Nat → Int) :
    (shared count width rate).heads.length = count ∧
    (shared count width rate).learn.length = width + count * width := by
  simp [shared, bankSize, weightCount, history]

-- Shape witness only. It does not assert equivalence to any existing ELF.
theorem fourHeads (rate : Nat → Int) :
    (shared 4 512 rate).heads.length = 4 ∧
    (shared 4 512 rate).learn.length = 2560 := sharedShape 4 512 rate

example : update (shared 2 2 (fun j => j+1)) [1, -1, 0, 0, 0, 0] true =
    [1, 1, 1, -1, 2, -2] := by decide

-- One signed recurrent weight is enough to predict the strict majority
-- of the complete decoded prefix. No fixed finite state space suffices
-- for this Boolean behavior over inputs of unbounded length.
def counter : Net := ⟨[], [], slot 0, [pair .add (slot 1) signedBit]⟩

def count (v : Int) (y : Bool) := if y then v+1 else v-1

theorem countStep (v : Int) (y : Bool) : update counter [v] y = [count v y] := by
  cases y <;> simp [update, counter, signedBit, features, block, Term.run, Op.apply, count]
  omega

def balance (xs : List Bool) := xs.foldl count 0

theorem counterScore (xs : List Bool) :
    predict counter (xs.foldl (update counter) []) = balance xs := by
  have h (ys : List Bool) (v : Int) :
      ys.foldl (update counter) [v] = [ys.foldl count v] := by
    induction ys generalizing v with
    | nil => rfl
    | cons y ys ih => rw [List.foldl_cons, countStep, ih, List.foldl_cons]
  cases xs with
  | nil => rfl
  | cons y ys =>
    have first : update counter [] y = [count 0 y] := by cases y <;> rfl
    rw [List.foldl_cons, first, h]; rfl

theorem distinguish (i j : Nat) :
    balance (List.replicate i true ++ List.replicate j false) = (i : Int) - j := by
  have h (k : Nat) (b : Bool) (v : Int) :
      (List.replicate k b).foldl count v = if b then v+k else v-k := by
    induction k generalizing v with
    | zero => simp
    | succ k ih =>
      rw [List.replicate_succ, List.foldl_cons, ih]
      cases b <;> simp [count] <;> omega
  simp [balance, List.foldl_append, h]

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


theorem beyondFinite {n : Nat} (m : Machine n) (s : Fin n)
    (same : ∀ xs : List Bool, 0 < m.out (xs.foldl m.step s) ↔
      0 < predict counter (xs.foldl (update counter) [])) : False := by
  let f := fun i : Nat => (List.replicate i true).foldl m.step s
  have less (i j : Nat) (lt : i < j) (eq : f i = f j) : False := by
    have h (k : Nat) := same (List.replicate k true ++ List.replicate i false)
    simp only [counterScore, distinguish] at h
    simp only [List.foldl_append] at h
    have hi := h i
    unfold f at eq
    rw [eq, h j] at hi
    omega
  have inj : ∀ {i j}, f i = f j → i = j := by
    intro i j eq
    rcases Nat.lt_trichotomy i j with a|a|a
    · exact (less i j a eq).elim
    · exact a
    · exact (less j i a eq.symm).elim
  let g := fun i => (f i).val
  have nd : ((List.range (n+1)).map g).Nodup :=
    List.pairwise_map.mpr (List.Pairwise.imp
      (fun ne eq => ne (inj (Fin.ext eq))) List.nodup_range)
  have bound := card _ (List.range n) nd (by
    intro v hv
    obtain ⟨i,_,rfl⟩ := List.mem_map.mp hv
    exact List.mem_range.mpr (f i).isLt)
  simp at bound
  omega

end MinArc.Network.Families

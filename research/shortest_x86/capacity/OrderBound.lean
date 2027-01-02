import Std

namespace MinArc.OrderBound

-- An edge encodes a whole consecutive run after a previous document.
-- Sentinel n is the initial state. The fixed file-length header is separate.
structure Edge where
  prev : Nat
  run : List Nat
  last : Nat
  bytes : Nat
  deriving DecidableEq

structure Cut where
  members : List Nat
  weight : Nat

def charge (cuts : List Cut) (prev : Nat) (xs : List Nat) : Nat :=
  match cuts with
  | [] => 0
  | c :: cs =>
    (if !c.members.contains prev && xs.any c.members.contains then c.weight else 0)
      + charge cs prev xs

-- If a subset still needs to be entered, either this run enters it or
-- the successor still owes the charge. This tolerates multiple entries.
theorem crossing (cs : List Cut) (p t : Nat) (r xs : List Nat) (ht : t ∈ r) :
    charge cs p (r ++ xs) ≤ charge cs p r + charge cs t xs := by
  induction cs with
  | nil => simp [charge]
  | cons c cs ih =>
    have reach : r.any c.members.contains = false → c.members.contains t = false := by
      intro h
      cases ht' : c.members.contains t with
      | false => rfl
      | true =>
        have yes : r.any c.members.contains = true := List.any_eq_true.mpr ⟨t,ht,ht'⟩
        simp [h] at yes
    simp only [charge, List.any_append]
    cases hr : r.any c.members.contains
    · rw [reach hr]
      cases c.members.contains p <;> cases xs.any c.members.contains <;> simp <;> omega
    · cases c.members.contains p <;> simp <;> omega

def value (f : Nat → Nat) (xs : List Nat) := (xs.map f).sum

theorem valuePerm (f : Nat → Nat) {xs ys : List Nat} (h : xs.Perm ys) :
    value f xs = value f ys := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [value] at *; omega
  | swap => simp [value]; omega
  | trans _ _ ih jh => exact ih.trans jh

theorem cutPerm (cs : List Cut) (p : Nat) {xs ys : List Nat} (h : xs.Perm ys) :
    charge cs p xs = charge cs p ys := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    have same : xs.any c.members.contains = ys.any c.members.contains := by
      apply Bool.eq_iff_iff.mpr
      simp only [List.any_eq_true,h.mem_iff]
    simp only [charge,same,ih]

def good (f u : Nat → Nat) (cs : List Cut) (e : Edge) : Bool :=
  e.run.contains e.last &&
  decide (value f e.run + charge cs e.prev e.run + u e.last ≤ e.bytes + u e.prev)

def route (table : List Edge) (prev : Nat) : List Edge → Bool
  | [] => true
  | e :: es => table.contains e && e.prev == prev && route table e.last es

def docs (es : List Edge) := es.flatMap Edge.run
def price (es : List Edge) := (es.map Edge.bytes).sum

theorem valueAppend (f : Nat → Nat) (a b : List Nat) :
    value f (a ++ b) = value f a + value f b := by
  induction a with
  | nil => simp [value]
  | cons _ _ ih => simp [value] at *; omega

theorem bound (f u : Nat → Nat) (cs : List Cut) (table : List Edge)
    (ok : table.all (good f u cs) = true) (prev : Nat) (es : List Edge)
    (path : route table prev es = true) :
    value f (docs es) + charge cs prev (docs es) ≤ price es + u prev := by
  induction es generalizing prev with
  | nil =>
    have empty : charge cs prev [] = 0 := by
      clear ok
      induction cs <;> simp_all [charge]
    simp [docs, value,empty]
  | cons e es ih =>
    simp only [route,Bool.and_eq_true, List.contains_iff,beq_iff_eq] at path
    rcases path with ⟨⟨mem,rfl⟩,tail⟩
    have localCost := List.all_eq_true.mp ok e mem
    simp only [good,Bool.and_eq_true,List.contains_iff,decide_eq_true_eq] at localCost
    have cut := crossing cs e.prev e.last e.run (docs es) localCost.1
    have rest := ih _ tail
    have split : docs (e::es) = e.run ++ docs es := by simp [docs]
    have sum : value f (e.run ++ docs es) = value f e.run + value f (docs es) := by
      exact valueAppend _ _ _
    have cost : price (e::es) = e.bytes + price es := by simp [price]
    rw [split,sum,cost]
    omega

theorem certificate (f u : Nat → Nat) (cs : List Cut) (table : List Edge)
    (ok : table.all (good f u cs) = true) (prev : Nat) (ids : List Nat)
    (n : Nat) (hit : n + u prev = value f ids + charge cs prev ids)
    (es : List Edge) (path : route table prev es = true) (covers : (docs es).Perm ids) :
    n ≤ price es := by
  have h := bound f u cs table ok prev es path
  rw [valuePerm f covers,cutPerm cs prev covers] at h
  omega

end MinArc.OrderBound

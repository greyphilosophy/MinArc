import Std

namespace Futures

-- Residual functions are canonical states. Bool observations give the
-- right-language equivalence of Myhill and Nerode.
variable {A B S : Type}
def residual (obs : List A → B) (u : List A) := fun z => obs (u ++ z)
def transition (r : List A → B) (a : A) := fun z => r (a :: z)

theorem refine (obs : List A → B) (u : List A) (a : A) :
    residual obs (u ++ [a]) = transition (residual obs u) a := by
  funext z
  simp [residual,transition]

theorem distinguish (obs : List A → B) (u v : List A) :
    residual obs u ≠ residual obs v ↔ ∃ z, obs (u++z) ≠ obs (v++z) := by
  constructor
  · intro h
    apply Classical.byContradiction
    intro bad
    apply h
    funext z
    exact Classical.byContradiction fun ne => bad ⟨z,ne⟩
  · rintro ⟨z,h⟩ eq
    exact h (congrFun eq z)

-- Every realizing machine maps onto the reachable residuals.
theorem necessary (obs : List A → B) (state : List A → S)
    (read : S → List A → B) (ok : ∀ u, read (state u) = residual obs u)
    (u v : List A) (h : residual obs u ≠ residual obs v) : state u ≠ state v := by
  intro eq
  apply h
  rw [← ok,← ok,eq]

-- Exact empirical distribution pooling via integer cross products.
theorem pool (a b n m : Nat) (same : a*m = b*n) :
    (a+b)*n = a*(n+m) ∧ (a+b)*m = b*(n+m) := by
  simp only [Nat.add_mul,Nat.mul_add,same]
  trivial

-- One recursive choice, including all side costs. Induction propagates
-- the decision through any depth of a binary context partition.
inductive Plan where
  | leaf (price : Nat)
  | fork (pool split : Nat) (left right : Plan)

def best : Plan → Nat
  | .leaf n => n
  | .fork a b x y => min a (b + best x + best y)

inductive Price : Plan → Nat → Prop where
  | leaf (n) : Price (.leaf n) n
  | pool (a b x y) : Price (.fork a b x y) a
  | split {x y i j} (a b) : Price x i → Price y j → Price (.fork a b x y) (b+i+j)

theorem optimal (p : Plan) : Price p (best p) ∧ ∀ n, Price p n → best p ≤ n := by
  induction p with
  | leaf n =>
    exact ⟨.leaf n,fun _ h => by cases h; exact Nat.le_refl _⟩
  | fork a b x y ix iy =>
    rw [best]
    constructor
    · by_cases h : a ≤ b + best x + best y
      · rw [Nat.min_eq_left h]; exact .pool _ _ _ _
      · rw [Nat.min_eq_right (by omega)]; exact .split _ _ ix.1 iy.1
    · intro n h
      cases h with
      | pool => omega
      | split _ _ l r =>
        have := ix.2 _ l
        have := iy.2 _ r
        omega

-- A finite observation of an autonomous generator. Stopping length is external.
def walk (f : S → S) (s : S) : Nat → S
  | 0 => s
  | i+1 => f (walk f s i)

theorem forward (f : S → S) (s : S) (i j : Nat)
    (h : walk f s i = walk f s j) (t : Nat) :
    walk f s (i+t) = walk f s (j+t) := by
  induction t with
  | zero => exact h
  | succ t ih => exact congrArg f ih

def Separate (x : Nat → B) (n m : Nat) :=
  ∀ i j, i < j → j < m → ∃ t, j+t < n ∧ x (i+t) ≠ x (j+t)

theorem injectivePrefix (x : Nat → B) (n m : Nat) (sep : Separate x n m)
    (f : S → S) (s : S) (emit : S → B)
    (ok : ∀ i, i < n → emit (walk f s i) = x i)
    (i j : Nat) (lt : i < j) (bound : j < m) : walk f s i ≠ walk f s j := by
  obtain ⟨t,room,ne⟩ := sep i j lt bound
  intro same
  apply ne
  rw [← ok _ (by omega),← ok _ room,forward f s i j same t]

-- A common output can hide only as many futures as there are hidden slots.
theorem capacity {α : Type} [DecidableEq α] (xs ys : List α)
    (distinct : xs.Nodup) (contained : ∀ x ∈ xs, x ∈ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨fresh,rest⟩ := List.nodup_cons.mp distinct
    have mem := contained x (by simp)
    have small := ih (ys.erase x) rest (by
      intro y hy
      apply (List.mem_erase_of_ne (show y ≠ x by intro e; subst y; contradiction)).2
      exact contained y (by simp [hy]))
    rw [List.length_erase_of_mem mem] at small
    have pos := List.length_pos_of_mem mem
    simp only [List.length_cons]
    omega

theorem insufficient [DecidableEq B] (words : List B) (distinct : words.Nodup)
    (slots : Nat) (future : Nat → B) (cover : ∀ w ∈ words, ∃ d < slots, future d = w)
    (few : slots < words.length) : False := by
  have h := capacity words ((List.range slots).map future) distinct (by
    intro w hw
    obtain ⟨d,lt,eq⟩ := cover w hw
    exact List.mem_map.mpr ⟨d,List.mem_range.mpr lt,eq⟩)
  simp at h
  omega

-- A chain of m states with a back-edge to b.
def next (m b : Nat) (hb : b < m) (i : Fin m) : Fin m :=
  if h : i.val+1 < m then ⟨i.val+1,h⟩ else ⟨b,hb⟩

def path (m b : Nat) (hb : b < m) := walk (next m b hb) ⟨0,by omega⟩

theorem initial (m b : Nat) (hb : b < m) (i : Nat) (hi : i < m) :
    (path m b hb i).val = i := by
  induction i with
  | zero => rfl
  | succ i ih =>
    have e := ih (by omega)
    unfold path at *
    rw [walk,next,dif_pos (by omega)]
    exact congrArg Nat.succ e

theorem synthesize (x : Nat → B) (n m b : Nat) (hb : b < m)
    (periodic : ∀ t, m+t < n → x (m+t) = x (b+t)) :
    ∀ i, i < n → x (path m b hb i).val = x i := by
  have cycle : path m b hb m = path m b hb b := by
    have prev := initial m b hb (m-1) (by omega)
    apply Fin.ext
    rw [initial _ _ _ _ hb]
    have e : path m b hb m = next m b hb (path m b hb (m-1)) := by
      exact (congrArg (path m b hb) (show m = m-1+1 by omega)).trans rfl
    rw [e,next,dif_neg (by omega)]
  intro i
  induction i using Nat.strongRecOn with
  | ind i ih =>
    intro hi
    by_cases small : i < m
    · rw [initial _ _ _ _ small]
    · obtain ⟨t,rfl⟩ := Nat.exists_eq_add_of_le (Nat.le_of_not_gt small)
      have eq : path m b hb (m+t) = path m b hb (b+t) := forward _ _ _ _ cycle t
      rw [eq,ih (b+t) (by omega) (by omega),← periodic t hi]


-- A pair of bytes shifts one byte at each transition. The current
-- forecast plus the vector of child forecasts fully determines behavior.
def readPair (label : A × A → B) (h : A × A) : List A → B
  | [] => label h
  | a :: w => readPair label (h.2,a) w

theorem pairQuotient (label : A × A → B) (h g : A × A) :
    readPair label h = readPair label g ↔
    label h = label g ∧ ∀ a, label (h.2,a) = label (g.2,a) := by
  constructor
  · intro e
    exact ⟨congrFun e [],fun a => congrFun e [a]⟩
  · rintro ⟨e,r⟩
    funext w
    match w with
    | [] => exact e
    | [a] => exact r a
    | _::_::_ => rfl

-- Any earlier coalescence repeats a whole remaining suffix.
theorem separation (x : Nat → B) (n m : Nat)
    (unique : ∀ i j, i < j → j < m → ¬ (∀ t, j+t < n → x (i+t) = x (j+t))) :
    Separate x n m := by
  intro i j lt room
  apply Classical.byContradiction
  intro h
  apply unique i j lt room
  intro t ht
  exact Classical.byContradiction fun ne => h ⟨t,ht,ne⟩

theorem calgaryCapacity : 2^18 < 519381 ∧ 519381 ≤ 2^19 ∧
    2^21 < 3141406 ∧ 3141406 ≤ 2^22 := by decide

end Futures

namespace Futures

-- One suffix occurrence test supplies every separation witness implicitly.
theorem suffixTest {B : Type} (x : Nat → B) (n last : Nat)
    (fresh : ∀ i < last, ∃ t, last+t < n ∧ x (i+t) ≠ x (last+t)) :
    Separate x n (last+1) := by
  intro i j lt hj
  obtain ⟨t,room,ne⟩ := fresh (i+(last-j)) (by omega)
  exact ⟨last-j+t,by omega,by
    rw [show i+(last-j+t) = i+(last-j)+t by omega,
        show j+(last-j+t) = last+t by omega]
    exact ne⟩

theorem counted (id : Nat → Nat) (m slots : Nat)
    (limit : ∀ i, id i < slots)
    (different : ∀ i j, i < j → j < m → id i ≠ id j) : m ≤ slots := by
  have nd (len start : Nat) (room : start+len ≤ m) :
      ((List.range' start len).map id).Nodup := by
    induction len generalizing start with
    | zero => simp
    | succ k ih =>
      rw [List.range'_succ,List.map_cons,List.nodup_cons]
      refine ⟨?_,ih _ (by omega)⟩
      intro mem
      obtain ⟨j,h,e⟩ := List.mem_map.mp mem
      have := List.mem_range'.mp h
      simp at this
      exact different start j (by omega) (by omega) e.symm
  have h := capacity _ (List.range slots) (nd m 0 (by omega)) (by
    intro a mem
    obtain ⟨i,_,rfl⟩ := List.mem_map.mp mem
    exact List.mem_range.mpr (limit i))
  simpa using h

end Futures

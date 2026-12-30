import Std

namespace Knowledge

-- Scores use signed fixed-point units. The host separately evaluates log2.
structure Decision where
  base : Int
  trial : Int

def gain (d : Decision) := d.base - d.trial

def total (ds : List Decision) := (ds.map gain).sum

theorem blocks (xs ys : List Decision) : total (xs ++ ys) = total xs + total ys := by
  induction xs with
  | nil => simp [total]
  | cons x xs ih =>
    unfold total at *
    simp only [List.cons_append,List.map_cons,List.sum_cons,ih, Int.add_assoc]

theorem accounting (ds : List Decision) :
    total ds = (ds.map Decision.base).sum - (ds.map Decision.trial).sum := by
  induction ds with
  | nil => simp [total]
  | cons x xs ih =>
    change total ([x] ++ xs) = _
    rw [blocks,ih]
    simp [total,gain]
    omega

-- Append-only evidence has a separate deployment view.
def retain {α : Type} [DecidableEq α] (xs : List α) (x : α) :=
  if x ∈ xs then xs else x :: xs

theorem retained {α : Type} [DecidableEq α] (xs : List α) (x y : α) :
    y ∈ retain xs x ↔ y = x ∨ y ∈ xs := by
  unfold retain
  split
  · rename_i h
    constructor
    · exact Or.inr
    · rintro (rfl|hy)
      · exact h
      · exact hy
  · simp

theorem idempotent {α : Type} [DecidableEq α] (xs : List α) (x : α) :
    retain (retain xs x) x = retain xs x := by
  have h : x ∈ retain xs x := (retained xs x x).mpr (Or.inl rfl)
  exact if_pos h

-- An observed equality is scoped to a concrete domain.
def same {α : Type} (domain : List α) (f g : α → Int) :=
  ∀ x ∈ domain, f x = g x

theorem substitute {α : Type} (xs : List α) (f g : α → Int)
    (h : same xs f g) (use : α → Int → Int) :
    xs.map (fun x => use x (f x)) = xs.map (fun x => use x (g x)) := by
  exact List.map_congr_left (fun x hx => congrArg (use x) (h x hx))

def clip (x : Int) := max 0 (min 4095 x)

theorem canonical (base a b : Int) : clip (base+a+b) = clip (base+b+a) := by
  congr 1
  omega

-- Sufficient statistics for constant corrections in a student bucket.
def loss (xs : List Int) (d : Int) := (xs.map (fun x => (x-d)*(x-d))).sum

theorem fit (xs : List Int) (d : Int) :
    loss xs d = loss xs 0 + (xs.length : Int)*(d*d) - (d*xs.sum + xs.sum*d) := by
  induction xs with
  | nil => simp [loss]
  | cons x xs ih =>
    have h (a : Int) : loss (x::xs) a = (x-a)*(x-a)+loss xs a := by simp [loss]
    rw [h,h,ih]
    simp only [List.length_cons,Int.natCast_add,Int.natCast_one,List.sum_cons,
      Int.add_mul,Int.mul_add,Int.one_mul,Int.sub_mul,Int.mul_sub,Int.sub_zero]
    omega

-- A deletion is safe in the current context when its lost payload
-- advantage is no larger than the actual reader saving.
theorem prune (withData withoutData withCode withoutCode : Int) :
    withoutData + withoutCode ≤ withData + withCode ↔
    withoutData - withData ≤ withCode - withoutCode := by omega

theorem conditional (a b c : Int) : (a-b)+(b-c) = a-c := by omega

theorem finiteChoice (scores : List Int) (v : Int) (h : v ∈ scores)
    (test : scores.all (fun z => decide (z ≤ v)) = true) :
    v ∈ scores ∧ ∀ z ∈ scores, z ≤ v :=
  ⟨h,fun z hz => of_decide_eq_true (List.all_eq_true.mp test z hz)⟩

end Knowledge

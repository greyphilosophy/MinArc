import Std

/- Abstract obligations for the independent-frame search. Native arithmetic,
   serialization and measured stream lengths are checked separately by replay. -/
namespace Recipes

abbrev Bytes := List UInt8

-- A canonical article has no independent length parameter.
def article (body : Bytes) : Nat × Bytes := (body.length, body)
theorem articles (bodies : List Bytes) :
    (bodies.map article).map Prod.snd = bodies := by
  simp [List.map_map, Function.comp_def, article]

structure Header where
  start : Nat
  offset : Nat
  dataSize : Nat
  mapSize : Nat

def regenerate (offset transformed : Nat) : Header :=
  ⟨256, offset, offset - 256, transformed + 28 - offset⟩

theorem resource (h : Header) (n : Nat) (hs : h.start = 256)
    (hd : h.start + h.dataSize = h.offset)
    (hm : h.offset + h.mapSize = n) (bound : 28 ≤ n) :
    regenerate h.offset (n - 28) = h := by
  cases h
  simp only [regenerate, Header.mk.injEq] at *
  exact ⟨by omega, trivial, by omega, by omega⟩

-- For a complete rectangle, read column-major lanes at the original index.
def lane (src : Nat → UInt8) (width col row : Nat) := src (width * row + col)

theorem unlane (src : Nat → UInt8) (width i : Nat) :
    lane src width (i % width) (i / width) = src i := by
  simp [lane, Nat.div_add_mod]

-- Causal state includes the word hash and all per-bit model updates.
def wordStep (state : Nat × Nat) (ch : Nat) : Nat × Nat :=
  if 97 ≤ ch ∧ ch ≤ 122 then ((state.1 * 31 + ch) % 2^32, state.2)
  else if state.1 = 0 then state else (0, state.1)

theorem wordBoundary (w prev ch : Nat) (nonzero : w ≠ 0) (sep : ch < 97 ∨ 122 < ch) :
    wordStep (w,prev) ch = (0,w) := by
  have h : ¬(97 ≤ ch ∧ ch ≤ 122) := by omega
  simp [wordStep, h, nonzero]

theorem causal {S A : Type} (step : S → A → S) (s : S) (past a b : List A) :
    ((past ++ a).take past.length).foldl step s =
    ((past ++ b).take past.length).foldl step s := by simp

def rate (bucket : Nat) := 8 + (256 >>> (bucket / 2))

theorem damping (a b : Nat) (h : a ≤ b) : rate b ≤ rate a := by
  simp only [rate, Nat.shiftRight_eq_div_pow]
  exact Nat.add_le_add_left (Nat.div_le_div_left
    (Nat.pow_le_pow_right (by decide) (show a / 2 ≤ b / 2 by omega))
    (Nat.pow_pos (by decide))) _

theorem hierarchyZero (z : Int) : z + (0 : Int).tdiv 256 = z := by simp

theorem spatial (i stride : Nat) (pos : 0 < stride) (ok : stride ≤ i) :
    i - stride < i := by omega

-- Every row lists complete frame costs including its four-byte header.
structure Row where
  pick : Nat
  menu : List Nat

def valid (row : Row) : Bool :=
  row.menu.contains row.pick && row.menu.all (fun v => row.pick ≤ v)

inductive Price : List Row → Nat → Prop
  | nil : Price [] 0
  | cons {r : Row} {rs : List Row} {x n : Nat} :
      x ∈ r.menu → Price rs n → Price (r :: rs) (x+n)

theorem attained (rs : List Row) (ok : rs.all valid = true) :
    Price rs (rs.map Row.pick).sum := by
  induction rs with
  | nil => exact .nil
  | cons r rs ih =>
    simp only [List.all_cons, Bool.and_eq_true] at ok
    simp only [List.map_cons, List.sum_cons]
    exact .cons (by simpa [valid] using (Bool.and_eq_true_iff.mp ok.1).1) (ih ok.2)

theorem minimum (reader n : Nat) (rs : List Row) (ok : rs.all valid = true)
    (p : Price rs n) : reader + (rs.map Row.pick).sum ≤ reader + n := by
  induction p with
  | nil => simp
  | @cons r rs x n hx _ ih =>
    simp only [List.all_cons, Bool.and_eq_true] at ok
    have h := List.all_eq_true.mp (Bool.and_eq_true_iff.mp ok.1).2 x hx
    have le : r.pick ≤ x := of_decide_eq_true h
    simp only [List.map_cons, List.sum_cons]
    have := ih ok.2
    omega

end Recipes

namespace Recipes

-- A nondegenerate input interval and a strictly interior 12-bit forecast
-- give both symbols at least one code point.
theorem split (lo hi p : Nat) (span : lo < hi) (hp : p < 4096) :
    lo ≤ lo + ((hi - lo) * p) / 4096 ∧ lo + ((hi - lo) * p) / 4096 < hi := by
  have bound : (hi - lo) * p < (hi - lo) * 4096 :=
    Nat.mul_lt_mul_of_pos_left hp (by omega)
  omega

-- Shortlisting the old program separately preserves the minimum over the union.
theorem portfolio (base reader n : Nat) (rs : List Row) (ok : rs.all valid = true)
    (p : Price rs n) :
    min base (reader + (rs.map Row.pick).sum) ≤ base ∧
    min base (reader + (rs.map Row.pick).sum) ≤ reader + n :=
  ⟨Nat.min_le_left _ _, Nat.le_trans (Nat.min_le_right _ _) (minimum reader n rs ok p)⟩

end Recipes
namespace Recipes.Articles
def split (x : Bytes) : List Bytes :=
  x.foldr (fun b acc => if b = 0 then [] :: acc else
    match acc with
    | [] => [[b]]
    | y :: ys => (b::y)::ys) [[]]

theorem appendBody (body rest : Bytes) (h : 0 ∉ body) (bs : List Bytes)
    (ok : split rest = [] :: bs) : split (body ++ rest) = body :: bs := by
  induction body with
  | nil => exact ok
  | cons c cs ih =>
    simp at h
    have e := ih h.2
    simp [split] at e
    simp [split, Ne.symm h.1, e]

def join (bs : List Bytes) : Bytes :=
  bs.foldr (fun b rest => 0 :: (b ++ rest)) []

theorem recover (bs : List Bytes) (ok : ∀ b ∈ bs, 0 ∉ b) :
    split (join bs) = [] :: bs := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    have e := appendBody b (join bs) (ok b (by simp)) bs
      (ih (fun t ht => ok t (by simp [ht])))
    change split (0 :: (b ++ join bs)) = _
    exact congrArg (List.cons []) e
end Recipes.Articles
namespace Recipes
-- Bounds for the second-level correction. The local row contains at most
-- 14 features plus the clipped global score and bias.

theorem scaledSum (terms : List Int)
    (bounded : ∀ v ∈ terms, -2097152 ≤ v ∧ v ≤ 2097152) :
    -(2097152 * (terms.length : Int)) ≤ terms.sum ∧
    terms.sum ≤ 2097152 * (terms.length : Int) := by
  induction terms with
  | nil => simp
  | cons v vs ih =>
    have head := bounded v (by simp)
    have tail := ih (fun w hw => bounded w (by simp [hw]))
    simp only [List.sum_cons, List.length_cons, Int.natCast_add, Int.natCast_one]
    omega

theorem mixerFits (terms : List Int) (n : terms.length ≤ 16)
    (bounded : ∀ v ∈ terms, -2097152 ≤ v ∧ v ≤ 2097152) :
    -33554432 ≤ terms.sum ∧ terms.sum ≤ 33554432 := by
  have := scaledSum terms bounded
  omega
end Recipes

import Init

namespace DerivativeMixer

-- The decoder indexes a two-bit label for each three-bit history.
def row (word hist : Nat) := word / 4^(hist%8) % 4

theorem boundedRow (word hist : Nat) : row word hist < 4 :=
  Nat.mod_lt _ (by decide)

theorem sameRow (word h h' : Nat) (same : h%8 = h'%8) :
    row word h = row word h' := by simp [row, same]

theorem pairs : ((List.range 4).map (fun j =>
    ((List.range 8).filter (fun h => row 50283 h == j)).length)) = [2,2,2,2] := by
  decide +kernel

-- Seven rows share an addressing loop, with disjoint regions.
def address (bank key : Nat) := bank*256+key

theorem boundedAddress (i k : Nat) (hi : i < 7) (hk : k < 256) :
    address i k < 1792 := by unfold address; omega

theorem noAlias (i j k l : Nat) (hk : k < 256) (hl : l < 256)
    (h : address i k = address j l) : i=j ∧ k=l := by
  unfold address at h
  omega

theorem confidence (lg depth : Nat) (a : lg ≤ 11) (b : depth < 8) :
    lg*8+depth < 256 := by omega

-- Integer algebra for the local affine logit. Other coordinates, the
-- selected row and the downstream coefficients are held constant.
def logit (base h : Int) (banks : List Int) := base + h + banks.sum*h

theorem slope (base h delta : Int) (banks : List Int) :
    logit base (h+delta) banks - logit base h banks = (1+banks.sum)*delta := by
  simp only [logit, Int.mul_add, Int.add_mul, Int.one_mul]
  omega

theorem credit (base h dx feature err : Int) (banks : List Int) :
    err*(logit base (h+dx*feature) banks - logit base h banks) =
    (err*(1+banks.sum))*feature*dx := by
  rw [slope]
  ac_rfl

-- Past error is observable after the bit. Scaled EMA with gain 1/8.
def lag (y p : Int) := y-p
def mean8 (past y p : Int) := 7*past + lag y p

theorem meanUpdate (past y p : Int) :
    mean8 past y p = 8*past + (lag y p - past) := by
  unfold mean8
  omega

-- A common deterministic rounding operation can be used at every step.
theorem sync (round8 : Int → Int) (past : Int) (ys : List (Int × Int)) :
    ys.foldl (fun a yp => round8 (mean8 a yp.1 yp.2)) past =
    (ys.map (fun yp => lag yp.1 yp.2)).foldl (fun a e => round8 (7*a+e)) past := by
  induction ys generalizing past with
  | nil => rfl
  | cons yp ys ih => exact ih (round8 (mean8 past yp.1 yp.2))

def choose : List Nat → Nat → Nat
  | [], c => c
  | x::xs, c => min x (choose xs c)

theorem optimal (xs : List Nat) (c n : Nat) :
    n ≤ choose xs c ↔ n ≤ c ∧ ∀ x ∈ xs, n ≤ x := by
  induction xs with
  | nil => simp [choose]
  | cons x xs ih => simp [choose, Nat.le_min, ih, and_left_comm]

theorem attained (xs : List Nat) (c : Nat) : choose xs c ∈ c :: xs := by
  induction xs with
  | nil => simp [choose]
  | cons x xs ih =>
    by_cases h : x ≤ choose xs c
    · simp [choose, Nat.min_eq_left h]
    · rw [choose, Nat.min_eq_right (by omega)]
      simp only [List.mem_cons] at *
      exact ih.imp_right Or.inr

end DerivativeMixer

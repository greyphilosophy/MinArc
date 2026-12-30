import Std

/-! Reasoning at the level of eligible words, byte spans and measured
    packets. Native tokenization and entropy coding are tested separately. -/
namespace AdaptiveGeneral

abbrev Word := List Nat
abbrev Book := List Word
def touch (d : Book) (w : Word) := (w :: d.erase w).take 255

theorem bounded (d : Book) (w : Word) : (touch d w).length ≤ 255 := by
  simp [touch]
  omega

inductive Code where
  | literal (w : Word)
  | ref (slot : Nat)

-- On the wire ESC 0 denotes a literal ESC. Dictionary references start at 1.
def quote (slot : Nat) : List Nat := [27,slot]
theorem distinct_escape (i : Nat) : quote 0 ≠ quote (i+1) := by
  simp [quote]

theorem quote_unique (i j : Nat) (h : quote i = quote j) : i = j := by
  simpa [quote] using h

def put (d : Book) (w : Word) : Code :=
  if w ∈ d then .ref (d.idxOf w + 1) else .literal w

def get (d : Book) : Code → Option Word
  | .literal w => some w
  | .ref 0 => none
  | .ref (k+1) => d[k]?

theorem slot_fits (d : Book) (w : Word) (h : w ∈ d) (b : d.length ≤ 255) :
    0 < d.idxOf w + 1 ∧ d.idxOf w + 1 ≤ 255 := by
  have := List.idxOf_lt_length h
  omega

theorem lookup (d : Book) (w : Word) (h : w ∈ d) : d[d.idxOf w]? = some w := by
  induction d with
  | nil => simp at h
  | cons a d ih =>
    by_cases ha : w = a
    · subst a
      simp
    · have hb : w ∈ d := (List.mem_cons.mp h).resolve_left ha
      simp [List.idxOf_cons,cond_eq_if,beq_iff_eq,Ne.symm ha,ih hb]

theorem get_put (d : Book) (w : Word) : get d (put d w) = some w := by
  unfold put
  split
  · exact lookup d w (by assumption)
  · rfl

def encode (d : Book) : List Word → List Code
  | [] => []
  | w :: ws => put d w :: encode (touch d w) ws

def decode (d : Book) : List Code → Option (List Word)
  | [] => some []
  | c :: cs => do
    let w ← get d c
    return w :: (← decode (touch d w) cs)

theorem roundtrip (d : Book) (ws : List Word) :
    decode d (encode d ws) = some ws := by
  induction ws generalizing d with
  | nil => rfl
  | cons w ws ih => simp [encode,decode,get_put,ih]

-- Splitting at a refined boundary and gathering the ordinary complement
-- loses no bytes, including the partial row truncated from the raster.
def boundary (a b width : Nat) := b - (b-a)%width
theorem trim (a b width : Nat) (hab : a ≤ b) (hw : width > 0) :
    a ≤ boundary a b width ∧ boundary a b width ≤ b ∧
    boundary a b width - a = width * ((b-a)/width) ∧
    b - boundary a b width < width := by
  have := Nat.mod_add_div (b-a) width
  have := Nat.mod_lt (b-a) hw
  unfold boundary
  omega

theorem split_join (xs : List Nat) (a len : Nat) :
    xs.take a ++ ((xs.drop a).take len ++ (xs.drop a).drop len) = xs := by
  rw [List.take_append_drop, List.take_append_drop]

def gather : List (List Nat × List Nat) → List Nat × List (List Nat)
  | [] => ([],[])
  | (plain,raster)::xs =>
    let rest := gather xs
    (plain ++ rest.1,raster :: rest.2)

def scatter : List Nat → List Nat → List (List Nat) → List Nat
  | n::ns,plain,r::rs => plain.take n ++ r ++ scatter ns (plain.drop n) rs
  | _,plain,_ => plain

theorem regions (xs : List (List Nat × List Nat)) :
    scatter (xs.map fun x => x.1.length) (gather xs).1 (gather xs).2 =
      xs.flatMap (fun x => x.1 ++ x.2) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rcases x with ⟨p,r⟩
    simp [gather,scatter,ih]

-- One percent margin on actual prefix bytes. No extrapolation theorem.
def advance (base ppm hybrid : Nat) := 100 * min ppm hybrid < 99 * base
theorem pruned (base ppm hybrid : Nat) (h : ¬advance base ppm hybrid) :
    99 * base ≤ 100 * ppm ∧ 99 * base ≤ 100 * hybrid := by
  unfold advance at h
  omega

def price (raw base : Nat) (retained : List Nat) :=
  retained.foldl min (min raw base)

theorem fallback (raw base : Nat) (retained : List Nat) :
    price raw base retained ≤ raw ∧ price raw base retained ≤ base := by
  have aux (l : List Nat) (n : Nat) : l.foldl min n ≤ n := by
    induction l generalizing n with
    | nil => exact Nat.le_refl _
    | cons y ys ih => exact Nat.le_trans (ih (min n y)) (Nat.min_le_left _ _)
  unfold price
  have := aux retained (min raw base)
  omega

-- Eliminating a pair of routing records and a group saves 26 bytes.
theorem bridge_cost (spans groups a b : Nat) :
    101 + 8*spans + 10*groups + b < 101 + 8*(spans+2) + 10*(groups+1) + a ↔
      b < a + 26 := by omega
end AdaptiveGeneral

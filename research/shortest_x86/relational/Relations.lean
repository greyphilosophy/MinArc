import Std

namespace Relational

-- A field of a later record can be copied only from a completed record.
theorem earlier (base stride row col : Nat) (hw : 0 < stride) (hr : 0 < row) :
    base + (row - 1) * stride + col < base + row * stride + col := by
  have h := Nat.mul_lt_mul_of_pos_right (show row - 1 < row by omega) hw
  omega

-- A pointer to the record following a prefix is its accumulated framed length.
def advance : List Nat → Nat → Nat
  | [], p => p
  | n :: ns, p => advance ns (p + 4 + n)

theorem relative (ns : List Nat) (p : Nat) :
    advance ns p = p + (ns.map (· + 4)).sum := by
  induction ns generalizing p with
  | nil => simp [advance]
  | cons n ns ih => simp only [advance, ih, List.map_cons, List.sum_cons]; omega

-- A rule can omit only a value that agrees with its causal prediction.
def residual (guess : Option Nat) (v : Nat) : List Nat :=
  if guess = some v then [] else [v]

def restore (guess : Option Nat) (r : List Nat) : Option Nat :=
  match r with
  | [] => guess
  | x :: _ => some x

theorem reversible (guess : Option Nat) (v : Nat) :
    restore guess (residual guess v) = some v := by
  unfold residual
  split <;> simp_all [restore]

theorem shorter (v : Nat) :
    (residual (some v) v).length < (residual none v).length := by
  simp [residual]

-- The two streams can choose different predictors without changing output.
theorem streams {A B C D : Type} (f : A → B) (g : B → A)
    (h : C → D) (k : D → C) (left : ∀ x, g (f x) = x)
    (right : ∀ x, k (h x) = x) (a : A) (c : C) :
    (g (f a), k (h c)) = (a,c) := by rw [left a, right c]

-- Price one shared packed reader, including all model tables, exactly once.
def cost (main pic reader : Nat) := 998 + 104 + 37781 + 4628 + main + pic + reader

theorem trade (m p d m' p' d' : Nat) :
    cost m' p' d' < cost m p d ↔ m' + p' + d' < m + p + d := by
  unfold cost
  omega

end Relational

namespace Relational

-- A suppressed bit has no fallback tag. The encoder must first establish
-- agreement, and the decoder derives exactly the same mask from its prefix.
def suppress (prediction : List (Option Bool)) (actual : List Bool) : List Bool :=
  match prediction, actual with
  | none :: ps, b :: bs => b :: suppress ps bs
  | some _ :: ps, _ :: bs => suppress ps bs
  | _, _ => []

def expand (prediction : List (Option Bool)) (wire : List Bool) : List Bool :=
  match prediction, wire with
  | some b :: ps, ws => b :: expand ps ws
  | none :: ps, w :: ws => w :: expand ps ws
  | _, _ => []

inductive Agrees : List (Option Bool) → List Bool → Prop
  | nil : Agrees [] []
  | literal {ps bs b} : Agrees ps bs → Agrees (none :: ps) (b :: bs)
  | copy {ps bs b} : Agrees ps bs → Agrees (some b :: ps) (b :: bs)

theorem exact {ps bs} (ok : Agrees ps bs) :
    expand ps (suppress ps bs) = bs := by
  induction ok with
  | nil => rfl
  | literal _ ih => simp [suppress, expand, ih]
  | copy _ ih => simp [suppress, expand, ih]

-- Two interleaved lanes permute the interior of the discovered directory.
def rank (i : Nat) := if 27 ≤ i ∧ i < 67 then
    if i < 47 then 2*i-27 else 2*i-66
  else i

def unrank (i : Nat) := if 27 ≤ i ∧ i < 67 then
    if i % 2 = 1 then (i+27)/2 else (i+66)/2
  else i

theorem permutation (i : Nat) :
    rank i < 96 ↔ i < 96 := by
  unfold rank
  (repeat' split) <;> omega

theorem inverse (i : Nat) : unrank (rank i) = i ∧ rank (unrank i) = i := by
  constructor <;> simp only [rank, unrank] <;> (repeat' split) <;> omega

end Relational

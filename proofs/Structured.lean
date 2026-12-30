import Std

namespace MinArc.Structured

-- A reference in rule n can point only into the already expanded dictionary.
-- Parse failures, empty input and byte costs are handled by the envelope.
inductive Symbol where
  | lit (b : UInt8)
  | pair (a b : Symbol)

def render : Symbol → List UInt8
  | .lit b => [b]
  | .pair a b => render a ++ render b

def emit (acc : List UInt8) : Symbol → List UInt8
  | .lit b => b :: acc
  | .pair a b => emit (emit acc b) a

theorem bootstrap (s : Symbol) (tail : List UInt8) :
    emit tail s = render s ++ tail := by
  induction s generalizing tail with
  | lit => rfl
  | pair a b ha hb => simp [emit, render, ha, hb]

-- At fixed region boundaries permutation changes training history but
-- restoration by the inverse map preserves original positions.
theorem restoreOrder {I A : Type} (read write : I → I)
    (inverse : ∀ i, read (write i) = i) (data : I → A) :
    (fun i => (fun j => data (read j)) (write i)) = data := by
  funext i
  simp [inverse]

-- An adaptive prediction shifts a signed value before coding it.
theorem residual (value prediction : Int) :
    value - prediction + prediction = value := by omega

-- Literal exceptions and valid tags must use a reversible map, including
-- inputs which happen to look like tags. Both ends learn the original word.
variable {S A : Type}
def forward (code : S → A → A) (learn : S → A → S) (s : S) : List A → List A
  | [] => []
  | x :: xs => code s x :: forward code learn (learn s x) xs

def backward (decode : S → A → A) (learn : S → A → S) (s : S) : List A → List A
  | [] => []
  | y :: ys =>
    let x := decode s y
    x :: backward decode learn (learn s x) ys

theorem adaptive (code decode : S → A → A) (learn : S → A → S)
    (inv : ∀ s x, decode s (code s x) = x) (s : S) (xs : List A) :
    backward decode learn s (forward code learn s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons a as ih => simp [forward, backward, inv, ih]

-- Model the disjoint signed sample and tag domains, including literal
-- input tags that would otherwise collide with a prediction error.
inductive Field where
  | sample (value : Int)
  | tag (delta : Int)
  | other (word : UInt32)

def exchange (valid : Int → Bool) (p : Int) : Field → Field
  | .sample x => if valid x then .tag (x-p) else .sample x
  | .tag d => if valid (p+d) then .sample (p+d) else .tag d
  | .other w => .other w

theorem exchangeTwice (valid : Int → Bool) (p : Int) (w : Field) :
    exchange valid p (exchange valid p w) = w := by
  cases w with
  | other => rfl
  | sample x =>
    have h : p + (x-p) = x := by omega
    cases hv : valid x <;> simp [exchange, hv, h]
  | tag d =>
    have h : p+d-p = d := by omega
    cases hv : valid (p+d) <;> simp [exchange, hv, h]

theorem learnedExchange (valid : Int → Bool) (predict : S → Int)
    (learn : S → Field → S) (s : S) (xs : List Field) :
    let code := fun t => exchange valid (predict t)
    backward code learn s (forward code learn s xs) = xs :=
  adaptive _ _ _ (fun t x => exchangeTwice valid (predict t) x) s xs

-- A record program specifies alternating header and sample lengths.
def scatter : List (List A × List A) → List A
  | [] => []
  | (h,x) :: xs => h ++ x ++ scatter xs

def gather : List (List A × List A) → List A × List A
  | [] => ([],[])
  | (h,x) :: xs => (h ++ (gather xs).1, x ++ (gather xs).2)

def restore : List (Nat × Nat) → List A → List A → List A
  | [], _, _ => []
  | (i,j) :: ns, h, x =>
    h.take i ++ x.take j ++ restore ns (h.drop i) (x.drop j)

theorem boundaries (xs : List (List A × List A)) :
    restore (xs.map fun p => (p.1.length,p.2.length)) (gather xs).1 (gather xs).2 =
      scatter xs := by
  induction xs with
  | nil => rfl
  | cons p xs ih =>
    obtain ⟨h,x⟩ := p
    simp [restore, gather, scatter, ih]

-- Left, upper and diagonal contexts are causal given positive lag.
theorem past (pos lag : Nat) (nonzero : 0 < lag) (available : lag ≤ pos) :
    pos - lag < pos := by omega

-- Both binary arithmetic subintervals are nonempty for an interior probability.
theorem partition (lo hi p : Nat) (h : lo < hi) (hp : 0 < p) (hu : p < 65536) :
    let mid := lo + (hi-lo)*(65536-p)/65536
    lo ≤ mid ∧ mid < hi := by
  have lt := Nat.mul_lt_mul_of_pos_left (show 65536-p < 65536 by omega)
    (show 0 < hi-lo by omega)
  dsimp
  omega

theorem spatial (bit : Bool) (mid code : Nat)
    (inside : if bit then mid+1 ≤ code else code ≤ mid) :
    decide (code > mid) = bit := by
  cases bit <;> simp_all <;> omega

-- Reader specialization can reverse a payload-only ranking.
theorem netWin (oldReader oldData newReader newData plan : Nat) :
    newReader + newData + plan < oldReader + oldData ↔
    plan < oldReader + oldData - (newReader + newData) := by omega

end MinArc.Structured

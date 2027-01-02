import Std
set_option maxHeartbeats 2000000

namespace MinArc.BinaryField

-- Coordinates in the polynomial basis 1, α with α² = α + 1.
abbrev E := Bool × Bool
def embed (x : Bool) : E := (x,false)
def plus (x y : E) : E := (x.1 ^^ y.1, x.2 ^^ y.2)
def mul (x y : E) : E :=
  ((x.1 && y.1) ^^ (x.2 && y.2),
   (x.1 && y.2) ^^ (x.2 && y.1) ^^ (x.2 && y.2))
def frob (x : E) := mul x x

theorem representation (x : Bool) : (embed x).1 = x := rfl
theorem residualInverse (x p : Bool) : ((x ^^ p) ^^ p) = x := by
  cases x <;> cases p <;> decide

-- A lag mask acts on the three previous bits, newest first.
abbrev Triple := Bool × Bool × Bool
def dot (m h : Triple) :=
  (m.1 && h.1) ^^ (m.2.1 && h.2.1) ^^ (m.2.2 && h.2.2)
def degree (m : Triple) : Nat :=
  if m.2.2 then 3 else if m.2.1 then 2 else if m.1 then 1 else 0

def better (loss : Triple → Nat) (a b : Triple) : Prop :=
  loss a < loss b ∨ (loss a = loss b ∧ degree a ≤ degree b)

-- A certified exhaustive search. Equal costs prefer lower degree.
def choose (loss : Triple → Nat) (a b : Triple) :=
  if loss a < loss b ∨ (loss a = loss b ∧ degree a ≤ degree b) then a else b

theorem search (loss : Triple → Nat) (xs : List Triple) (seed : Triple) :
    ∀ m ∈ seed :: xs, better loss (xs.foldl (choose loss) seed) m := by
  induction xs generalizing seed with
  | nil => simp [better]
  | cons a xs ih =>
    intro m hm
    rw [List.foldl_cons]
    have h := ih (choose loss seed a)
    have hs := h _ (List.mem_cons_self)
    simp only [List.mem_cons] at hm
    rcases hm with rfl | rfl | tail
    · unfold better at *
      unfold choose at *
      split <;> split at hs <;> omega
    · unfold better at *
      unfold choose at *
      split <;> split at hs <;> omega
    · exact h _ (List.mem_cons_of_mem _ tail)

def masks : List Triple :=
  [ (false,false,false), (true,false,false), (false,true,false), (true,true,false),
    (false,false,true), (true,false,true), (false,true,true), (true,true,true) ]

theorem exhaustive (loss : Triple → Nat) (m : Triple) :
    better loss (masks.foldl (choose loss) (false,false,false)) m := by
  have all : ∀ t : Triple, t ∈ masks := by simp only [Prod.forall]; decide
  exact search loss masks _ m (List.mem_cons_of_mem _ (all m))

theorem minimalDegree (loss : Triple → Nat) (winner : Triple)
    (optimal : ∀ m, better loss winner m) (exact : loss winner = 0)
    (m : Triple) (fits : loss m = 0) : degree winner ≤ degree m := by
  have h := optimal m
  unfold better at h
  omega

theorem embedding : ∀ a b : Bool,
    plus (embed a) (embed b) = embed (a ^^ b) ∧
    mul (embed a) (embed b) = embed (a && b) := by decide

theorem embeddedRecurrence : ∀ m h : Triple,
    plus (mul (embed m.1) (embed h.1))
      (plus (mul (embed m.2.1) (embed h.2.1))
            (mul (embed m.2.2) (embed h.2.2))) = embed (dot m h) := by simp only [Prod.forall]; decide

theorem orbit : ∀ x y : E, frob (frob x) = x ∧
    frob (plus x y) = plus (frob x) (frob y) ∧
    frob (mul x y) = mul (frob x) (frob y) ∧
    (frob x = frob y ↔ x = y) := by simp only [Prod.forall]; decide

-- Quadratics on GF(4), evaluated at 0, 1 and α.
def poly (a b c x : E) := plus (mul (plus (mul a x) b) x) c
theorem interpolation : ∀ a b c : E,
    poly a b c (embed false) = embed false →
    poly a b c (embed true) = embed false →
    poly a b c (false,true) = embed false →
    a = embed false ∧ b = embed false ∧ c = embed false := by simp only [Prod.forall]; decide

theorem linearity : ∀ a b c d e f x : E,
    poly (plus a d) (plus b e) (plus c f) x =
    plus (poly a b c x) (poly d e f x) := by
  intro a b c d e f x
  have dist : ∀ u v w : E, mul (plus u v) w = plus (mul u w) (mul v w) := by simp only [Prod.forall]; decide
  have swap : ∀ u v w z : E, plus (plus u v) (plus w z) = plus (plus u w) (plus v z) := by simp only [Prod.forall]; decide
  unfold poly
  rw [dist a d x, swap (mul a x), dist, swap]

theorem unique (a b c d e f : E)
    (h : ∀ x ∈ [embed false, embed true, (false,true)], poly a b c x = poly d e f x) :
    a = d ∧ b = e ∧ c = f := by
  have zero : ∀ u v : E, plus u v = embed false ↔ u = v := by simp only [Prod.forall]; decide
  have eq : ∀ x ∈ [embed false, embed true, (false,true)],
      poly (plus a d) (plus b e) (plus c f) x = embed false := by
    intro x hx
    rw [linearity, zero]
    exact h x hx
  have z := interpolation _ _ _ (eq _ (by simp)) (eq _ (by simp)) (eq _ (by simp))
  simpa only [zero] using z

def replay {S : Type} (step : S → Bool → S) (guess : S → Bool) (s : S) :
    List Bool → List Bool
  | [] => []
  | b :: bs => (b ^^ guess s) :: replay step guess (step s b) bs

def recover {S : Type} (step : S → Bool → S) (guess : S → Bool) (s : S) :
    List Bool → List Bool
  | [] => []
  | r :: rs => let b := r ^^ guess s
               b :: recover step guess (step s b) rs

theorem synchronization {S : Type} (step : S → Bool → S) (guess : S → Bool)
    (s : S) (xs : List Bool) :
    recover step guess s (replay step guess s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons b bs ih => rw [replay, recover]; rw [residualInverse, ih]

-- Explicit exception indices with an already framed count.
theorem residualBound (frame count width raw : Nat) (h : frame + count * width < raw) :
    count * width < raw - frame := by omega

structure Cost where
  reader : Nat
  header : Nat
  stream : Nat

def total (c : Cost) := c.reader + c.header + c.stream
theorem minimum (a b : Cost) (h : total a ≤ total b) :
    ∀ c ∈ [a,b], total a ≤ total c := by
  simp [h]

end MinArc.BinaryField

namespace MinArc.BinaryField

-- Size of a sparse residual list paying width bits per exception.
def sparseBits (width : Nat) : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then width else 0) + sparseBits width bs

theorem sparseCost (width : Nat) (xs : List Bool) :
    sparseBits width xs = xs.count true * width := by
  induction xs with
  | nil => simp [sparseBits]
  | cons b bs ih => cases b <;> simp [sparseBits, ih, List.count_cons, Nat.add_mul, Nat.add_comm]

theorem boundedMix (p t scale : Nat) (hp : p < scale) (ht : t < scale) :
    (15*p+t+8)/16 < scale := by omega

end MinArc.BinaryField

namespace MinArc.BinaryField

abbrev Transition := Triple × Bool

def mistakes (rows : List Transition) (mask : Triple) :=
  ((rows.take 32).map fun r => dot mask r.1 ^^ r.2).count true

def discover (rows : List Transition) :=
  masks.foldl (choose (mistakes rows)) (false,false,false)

theorem leastExact (rows : List Transition) (candidate : Triple)
    (fits : mistakes rows candidate = 0) :
    mistakes rows (discover rows) = 0 ∧ degree (discover rows) ≤ degree candidate := by
  have h : better (mistakes rows) (discover rows) candidate :=
    exhaustive (mistakes rows) candidate
  unfold better at h
  omega

theorem embeddingPreservesLoss (rows : List Transition) (m : Triple) :
    ((rows.take 32).map (fun r =>
      (plus (mul (embed m.1) (embed r.1.1))
        (plus (mul (embed m.2.1) (embed r.1.2.1))
              (mul (embed m.2.2) (embed r.1.2.2)))).1 ^^ r.2)).count true =
    mistakes rows m := by
  simp only [embeddedRecurrence, representation, mistakes, dot]

-- A sparse list of at most two positions among 32 needs at most ten
-- index bits. The framing must still include the count and model.
theorem gatedSparse (rows : List Transition)
    (gate : mistakes rows (discover rows) ≤ 2) :
    5 * mistakes rows (discover rows) ≤ 10 := by omega

end MinArc.BinaryField

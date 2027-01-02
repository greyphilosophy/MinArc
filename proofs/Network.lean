import Std

/-!
A causal integer network language. Slots are numbered from the newest
value. A block is an ordered DAG: a slot can only see the input or a
previous node. Out-of-range reads return zero. State includes weights,
optimizer memory, recurrent activations and any decoder-visible history.
-/
namespace MinArc.Network

inductive Op where
  | add | mul | sub | div
  deriving DecidableEq, Repr

def Op.apply : Op → Int → Int → Int
  | .add, a, b => a + b
  | .mul, a, b => a * b
  | .sub, a, b => a - b
  | .div, a, b => a / b

inductive Term where
  | lit (value : Int)
  | slot (index : Nat)
  | relu (arg : Term)
  | pair (op : Op) (left right : Term)
  deriving DecidableEq, Repr

abbrev Vec := List Int
open Term

def Term.run (v : Vec) : Term → Int
  | lit z => z
  | slot i => v[i]?.getD 0
  | relu t => max 0 (run v t)
  | pair op a b => op.apply (run v a) (run v b)

def block (v : Vec) : List Term → Vec
  | [] => v
  | t :: ts => block (t.run v :: v) ts

theorem compose (v : Vec) (a b : List Term) :
    block v (a ++ b) = block (block v a) b := by
  induction a generalizing v with
  | nil => rfl
  | cons _ _ ih => exact ih _

theorem width (v : Vec) (xs : List Term) :
    (block v xs).length = v.length + xs.length := by
  induction xs generalizing v with
  | nil => simp [block]
  | cons _ _ ih => rw [block, ih]; simp; omega

structure Net where
  hidden : List Term
  heads : List Term
  mixer : Term
  learn : List Term
  deriving DecidableEq, Repr

def features (n : Net) (s : Vec) : Vec :=
  let h := block s n.hidden
  (n.heads.map (Term.run h)) ++ h

theorem featureCount (n : Net) (s : Vec) :
    (features n s).length = n.heads.length + (s.length + n.hidden.length) := by
  simp [features, width]

-- The learning phase alone receives the observed bit.
def predict (n : Net) (s : Vec) := n.mixer.run (features n s)
def update (n : Net) (s : Vec) (y : Bool) : Vec :=
  n.learn.map (Term.run ((if y then 1 else 0) :: features n s))

theorem updateWidth (n : Net) (s : Vec) (y : Bool) :
    (update n s y).length = n.learn.length := by simp [update]

-- A learnt scalar coefficient moves in the signed error direction.
def gradient (weight rate input error : Term) :=
  pair .add weight (pair .mul rate (pair .mul input error))

theorem gradientRule (s : Vec) (w r x e : Term) :
    (gradient w r x e).run s = w.run s + r.run s * (x.run s * e.run s) := rfl

-- A head can read all shared hidden slots, including learned embeddings.
def dot (bias : Term) (edges : List (Term × Term)) :=
  edges.foldl (fun z p => pair .add z (pair .mul p.1 p.2)) bias

def dense (inputs weights count : Nat) : Term :=
  dot (lit 0) ((List.range count).map fun i => (slot (inputs+i), slot (weights+i)))

-- A generated bank of heads with a shared input and disjoint weight rows.
def bank (count width : Nat) :=
  (List.range count).map fun j => dense 0 (width + j * width) width

theorem bankSize (count width : Nat) : (bank count width).length = count := by
  simp [bank]

theorem disjoint (width i j a b : Nat) (before : i < j)
    (ha : a < width) :
    width + i*width + a ≠ width + j*width + b := by
  have h := Nat.mul_le_mul_right width before
  rw [Nat.succ_mul] at h
  omega

-- Predictor traces include final state, so the result composes over files.
def trace {S : Type} (out : S → Int) (step : S → Bool → S)
    (s : S) : List Bool → List Int × S
  | [] => ([],s)
  | y :: ys =>
    let t := trace out step (step s y) ys
    (out s :: t.1, t.2)

theorem simulation {A B : Type} (f : A → B) (p : A → Int) (q : B → Int)
    (u : A → Bool → A) (v : B → Bool → B)
    (forecast : ∀ s, q (f s) = p s) (learn : ∀ s y, v (f s) y = f (u s y))
    (s : A) (ys : List Bool) :
    trace q v (f s) ys = (trace p u s ys).map id f := by
  induction ys generalizing s with
  | nil => rfl
  | cons y ys ih => simp [trace, forecast, learn, ih]

-- Construct an indicator using integer ReLUs only.
def indicator (x : Term) (i : Int) :=
  relu (pair .sub (lit 1) (pair .add (relu (pair .sub x (lit i)))
                                     (relu (pair .sub (lit i) x))))

theorem exactIndicator (s : Vec) (x : Term) (i : Int) :
    (indicator x i).run s = if x.run s = i then 1 else 0 := by
  simp only [indicator, Term.run, Op.apply]
  split <;> omega

-- Compile arbitrary finite-state predictions and transitions to literal
-- weights. No function argument survives in the generated network.
structure Machine (n : Nat) where
  out : Fin n → Int
  step : Fin n → Bool → Fin n

def table (x : Term) : (n : Nat) → (Fin n → Int) → Term
  | 0, _ => lit 0
  | n+1, f =>
    pair .add (pair .mul (indicator x n) (lit (f (Fin.last n))))
      (table x n (fun i => f i.castSucc))

theorem lookup (x : Term) (s : Vec) (n : Nat) (f : Fin n → Int) (k : Nat)
    (hx : x.run s = k) :
    (table x n f).run s = if h : k < n then f ⟨k,h⟩ else 0 := by
  induction n with
  | zero => simp [table, Term.run]
  | succ n ih =>
    rw [table, Term.run, Term.run, exactIndicator, hx, Term.run, ih]
    by_cases e : k = n
    · subst k; simp [Op.apply, Fin.last]
    · have ne : (k : Int) ≠ (n : Int) := by omega
      by_cases b : k < n
      · simp [Op.apply, ne, b, Nat.lt_succ_of_lt b, Fin.castSucc]
      · have c : ¬ k < n+1 := by omega
        simp [Op.apply, ne, b, c]

def mux (y a b : Term) :=
  pair .add a (pair .mul y (pair .sub b a))

def compile {n : Nat} (m : Machine n) : Net :=
  ⟨[], [], table (slot 0) n m.out,
   [mux (slot 0) (table (slot 1) n fun i => (m.step i false).val)
                 (table (slot 1) n fun i => (m.step i true).val)]⟩

def encode {n : Nat} (s : Fin n) : Vec := [s.val]

theorem finiteForecast {n : Nat} (m : Machine n) (s : Fin n) :
    predict (compile m) (encode s) = m.out s := by
  change (table (slot 0) n m.out).run (encode s) = _
  rw [lookup _ _ _ _ s.val rfl, dif_pos s.isLt]

theorem finiteLearn {n : Nat} (m : Machine n) (s : Fin n) (y : Bool) :
    update (compile m) (encode s) y = encode (m.step s y) := by
  let v : Vec := (if y then 1 else 0) :: encode s
  have h (b : Bool) := lookup (slot 1) v n
    (fun i => ((m.step i b).val : Int)) s.val rfl
  change [(mux (slot 0) (table (slot 1) n fun i => (m.step i false).val)
    (table (slot 1) n fun i => (m.step i true).val)).run v] = _
  unfold mux
  simp only [Term.run, h, dif_pos s.isLt]
  cases y <;> simp [v, encode, Term.run, Op.apply, s.isLt] <;> omega

theorem finiteCoverage {n : Nat} (m : Machine n) (s : Fin n) (ys : List Bool) :
    trace (predict (compile m)) (update (compile m)) (encode s) ys =
      (trace m.out m.step s ys).map id encode :=
  simulation encode _ _ _ _ (finiteForecast m) (finiteLearn m) s ys

end MinArc.Network

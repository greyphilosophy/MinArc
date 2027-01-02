import Std

namespace MinArc.Discovery

-- The architecture language shares one count prior and a recurrent leaf
-- implementation. Pairs can be composed before the learned gate.
inductive Graph where
  | expert (id : Nat)
  | mean (a b : Graph)
  | residual (a b : Graph)
  | route (a b : Graph)
  | gate (a b : Graph)
  deriving DecidableEq, Repr

open Graph
def pair (n : Nat) := mean (expert n) (expert (n+1))
def four (n : Nat) := mean (pair n) (pair (n+2))

-- C++ mode, number of leaves, prediction graph
def shapes : List (Nat × Nat × Graph) :=
  [(0,1,expert 0), (1,2,pair 0), (1,4,four 0), (1,8,mean (four 0) (four 4)),
   (2,2,residual (expert 0) (expert 1)), (3,2,route (expert 0) (expert 1)),
   (4,2,gate (expert 0) (expert 1)), (5,4,gate (pair 0) (pair 2))]

def leaves : Graph → List Nat
  | expert i => [i]
  | mean a b | residual a b | route a b | gate a b => leaves a ++ leaves b

theorem wellFormed : shapes.all (fun (_,k,g) => leaves g == List.range k) = true := by decide

-- Rate numerator over 64. The zero-based position in menu is the plan ID.
def menu : List (List Nat) := shapes.flatMap fun (mode,k,_) =>
  [64,104,144].flatMap fun w => [1,2,3].map fun r => [mode,k,w,r]

theorem coverage : menu.length = 72 ∧ menu.Nodup := by decide

-- Each leaf is supplied by the online learner. A score is a signed
-- fixed-grid coordinate. The algebra is parametric in the combiner.
structure Algebra where
  mean : Int → Int → Int
  residual : Int → Int → Int
  route : Bool
  gate : Int → Int → Int

def eval (op : Algebra) (leaf : Nat → Int) : Graph → Int
  | expert i => leaf i
  | mean a b => op.mean (eval op leaf a) (eval op leaf b)
  | residual a b => op.residual (eval op leaf a) (eval op leaf b)
  | route a b => if op.route then eval op leaf b else eval op leaf a
  | gate a b => op.gate (eval op leaf a) (eval op leaf b)

structure Learner (S : Type) where
  readout : S → Algebra
  leaf : S → Nat → Int
  update : S → Bool → Int → S

variable {S : Type}
def predict (l : Learner S) (g : Graph) (s : S) :=
  eval (l.readout s) (l.leaf s) g

def learn (l : Learner S) (g : Graph) (s : S) (y : Bool) :=
  l.update s y (predict l g s)

theorem causal (l : Learner S) (g : Graph) (s : S) (xs ys : List Bool) :
    (xs ++ ys).foldl (learn l g) s =
    ys.foldl (learn l g) (xs.foldl (learn l g) s) := List.foldl_append

-- Substitution inside arbitrary single-hole mean/gate contexts.
inductive Context where
  | hole
  | average (c : Context) (other : Graph)
  | vote (c : Context) (other : Graph)

def plug (g : Graph) : Context → Graph
  | .hole => g
  | .average c b => mean (plug g c) b
  | .vote c b => gate (plug g c) b

theorem substitute (op : Algebra) (l : Nat → Int) (a b : Graph)
    (h : eval op l a = eval op l b) (c : Context) :
    eval op l (plug a c) = eval op l (plug b c) := by
  induction c <;> simp_all [plug, eval]

theorem contract (op : Algebra) (l : Nat → Int) (a : Graph)
    (idem : ∀ x, op.mean x x = x) (c : Context) :
    eval op l (plug (mean a a) c) = eval op l (plug a c) :=
  substitute op l (mean a a) a (idem (eval op l a)) c

-- Exact derivative of the squared-residual proxy along a continuous
-- mixture direction, with denominators cleared for rational step t/n.
-- r = target - current prediction, v = added prediction - current.
def tangent (r v : Int) := -(r+r)*v
theorem expansion (r v n t : Int) :
    (n*r-t*v)*(n*r-t*v) =
      n*n*(r*r) + n*t*tangent r v + t*t*(v*v) := by
  simp only [tangent, Int.sub_eq_add_neg, Int.neg_mul, Int.mul_neg, Int.neg_neg,
    Int.mul_add, Int.add_mul, Int.neg_add, Int.mul_assoc, Int.mul_comm, Int.mul_left_comm]
  omega

-- The difference quotient differs from tangent by (t/n)*v².
-- For any positive tolerance 1/e, steps |t/n| < 1/(e*(v²+1)) suffice.
theorem limitBound (v n t e : Nat) (small : t * (v*v+1) * e < n) :
    t * (v*v) * e < n :=
  Nat.lt_of_le_of_lt (Nat.mul_le_mul_right e
    (Nat.mul_le_mul_left t (Nat.le_succ _))) small

theorem interaction (u v : Int) :
    (u+v)*(u+v) - u*u - v*v = u*v + u*v := by
  simp only [Int.mul_add, Int.add_mul, Int.mul_comm]; omega

-- Exact discrete derivatives on any byte-price rectangle.
def slope (a b : Nat) : Int := (b:Int) - a
def mixed (a b c d : Nat) := slope c d - slope a b

theorem joint (a b c d : Nat) :
    slope a d = slope a b + slope a c + mixed a b c d := by
  unfold mixed slope; omega

theorem curvature (a b c : Nat) (m M : Int)
    (h : m ≤ slope b c - slope a b ∧ slope b c - slope a b ≤ M) :
    slope a b + m ≤ slope b c ∧ slope b c ≤ slope a b + M := by omega

-- Stream, then three complete ELF sizes. Winner selection does not use
-- the proxy loss. Earlier rows win ties.
structure Row where
  stream : Nat
  plain : Nat
  ter : Nat
  noInline : Nat
  deriving Repr

def Row.price (r : Row) := min r.plain (min r.ter r.noInline)
abbrev valid (r : Row) := r.stream ≤ r.price

theorem accounting (r : Row) (h : valid r) :
    r.stream + (r.price-r.stream) = r.price := Nat.add_sub_of_le h

def pick (rs : List Row) : Nat :=
  (rs.zipIdx.foldl (fun best p =>
    if p.1.price < best.1 then (p.1.price,p.2) else best)
      (rs.head?.map Row.price |>.getD 0, 0)).2

def expand (rs : List Row) : List (List Nat) :=
  let i := pick rs
  match menu[i]?, rs[i]?, rs[i-1]? with
  | some [mode,k,_,3], some cur, some prev =>
    if slope prev.price cur.price < 0 then
      ([32,48,64,80,96].flatMap fun w =>
        [3,4,5,6,8].map fun r => [mode,k,w,r]).filter fun p => !menu.contains p
    else []
  | _,_,_ => []

-- A checker covers every plan and every compiler option, even when
-- compiler flags change the ordering. Stream-only pruning needs a
-- lower bound on the remaining reader bytes.
theorem prune (s lower reader incumbent : Nat)
    (h : lower ≤ reader) (bound : incumbent ≤ s+lower) :
    incumbent ≤ s+reader := by omega

def complete (plans : List (List Nat)) (rs : List Row) (idx value : Nat) : Bool :=
  (plans.length == rs.length) && (idx == pick rs) &&
  (rs[idx]?.map Row.price == some value) &&
  rs.all (fun r => decide (valid r) && decide (value ≤ r.price))

theorem certified (plans : List (List Nat)) (rs : List Row) (idx value : Nat)
    (h : complete plans rs idx value = true) :
    rs[idx]?.map Row.price = some value ∧
      ∀ r ∈ rs, value ≤ r.plain ∧ value ≤ r.ter ∧ value ≤ r.noInline := by
  simp only [complete, Bool.and_eq_true, beq_iff_eq, List.all_eq_true,
    decide_eq_true_eq] at h
  refine ⟨h.1.2, ?_⟩
  intro r hr
  have p := (h.2 r hr).2
  unfold Row.price at p
  omega

end MinArc.Discovery

namespace MinArc.Discovery

-- A pair carries a shared error plus opposite disagreement residuals.
-- For errors a,b in fixed-grid units this is the squared-loss decomposition
-- with denominators cleared. It is not an arithmetic-stream price.
theorem residualSplit (a b : Int) :
    (a+b)*(a+b) + (a-b)*(a-b) = 2*(a*a+b*b) := by
  simp only [Int.sub_eq_add_neg, Int.neg_mul, Int.mul_neg, Int.neg_neg,
    Int.mul_add, Int.add_mul, Int.mul_comm]
  omega

-- Equality through all reachable states suffices for substitution during
-- learning. A match at just one instant does not suffice.
theorem sameTrajectory {T : Type} (l : Learner T) (a b : Graph)
    (agree : ∀ s, predict l a s = predict l b s) (xs : List Bool) (s : T) :
    xs.foldl (learn l a) s = xs.foldl (learn l b) s := by
  have e : learn l a = learn l b := by
    funext t y
    simp [learn, agree]
  rw [e]

-- A completed byte rectangle can improve even when neither single edit does.
theorem synergy (a b c d : Nat) :
    d < a ↔ mixed a b c d < -(slope a b + slope a c) := by
  unfold mixed slope
  omega

end MinArc.Discovery

namespace MinArc.Discovery

-- Simultaneous local changes to width and rate. Always include cross
-- terms, even when one of the individual edits would lose.
def firstTwo (rs : List Row) := menu ++ expand (rs.take menu.length)

def refineGrid (rs : List Row) : List (List Nat) :=
  let ps := firstTwo rs
  match ps[pick (rs.take ps.length)]? with
  | some [mode,k,w,r] =>
    ([w-16,w-8,w-4,w-1,w,w+1,w+4,w+8,w+16].flatMap fun u =>
      [r-1,r,r+1].filterMap fun v =>
        let p := [mode,k,u,v]
        if u > 0 && u ≤ 256 && v > 0 && v ≤ 8 && !ps.contains p then some p else none)
  | _ => []

end MinArc.Discovery

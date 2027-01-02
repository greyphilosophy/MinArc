import proofs.NetworkCode

namespace MinArc.Network
open Term Code

-- Positive gate selects an edit. Negative gate restores the last graph;
-- the observations since the edit are not rewound. A replacement can
-- rewire, merge, prune or change update rules. Growth retains old nodes.
structure Plan where
  initial : Net
  gate : Term
  grow : List Net
  replace : List Net
  deriving DecidableEq

structure Live where
  model : Net
  memory : Vec
  stack : List Net
  deriving DecidableEq

def start (p : Plan) : Live := ⟨p.initial, [], []⟩

def extend (old patch : Net) : Net :=
  ⟨old.hidden ++ patch.hidden, old.heads ++ patch.heads, patch.mixer,
    old.learn ++ patch.learn⟩

theorem capacity (old patch : Net) :
    (extend old patch).hidden.length = old.hidden.length + patch.hidden.length ∧
    (extend old patch).heads.length = old.heads.length + patch.heads.length ∧
    (extend old patch).learn.length = old.learn.length + patch.learn.length := by
  simp [extend]

def install (s : Live) (m : Net) : Live :=
  ⟨m, s.memory, s.model :: s.stack⟩

def undo (s : Live) : Live :=
  match s.stack with
  | [] => s
  | old :: rest => ⟨old, s.memory, rest⟩

theorem restore (s : Live) (m : Net) : undo (install s m) = s := rfl

def edit (p : Plan) (s : Live) (action : Int) : Live :=
  if action < 0 then undo s
  else if action = 0 then s
  else
    let i := action.toNat - 1
    match p.grow[i]? with
    | some patch => install s (extend s.model patch)
    | none =>
      match p.replace[i - p.grow.length]? with
      | some replacement => install s replacement
      | none => s

def score (s : Live) := predict s.model s.memory
def guess (s : Live) : Bool := decide (0 < score s)

-- Gate inputs are outcome, old score, old head outputs and old features.
-- New state is computed before editing and transferred by slot number.
def learn (p : Plan) (s : Live) (y : Bool) : Live :=
  let v := (if y then 1 else 0) :: score s :: features s.model s.memory
  edit p {s with memory := update s.model s.memory y} (p.gate.run v)

def frozen (n : Net) : Plan := ⟨n, lit 0, [], []⟩

theorem staticStep (n : Net) (s : Vec) (y : Bool) :
    learn (frozen n) ⟨n,s,[]⟩ y = ⟨n,update n s y,[]⟩ := by
  simp [learn, edit, frozen, Term.run]

-- One constant initial state is installed using literal terms on the
-- first update. The first output is the machine's actual initial score.
def boot {n : Nat} (m : Machine n) (s : Fin n) : Plan :=
  let init : Net := ⟨[], [lit (-1)], lit (m.out s),
    [mux (slot 0) (lit (m.step s false).val) (lit (m.step s true).val)]⟩
  -- Slot 2 contains the initial negative marker, then a nonnegative state.
  ⟨init, relu (pair .sub (lit 0) (slot 2)), [], [compile m]⟩

def running {n : Nat} (m : Machine n) (s : Fin n) (stack : List Net) : Live :=
  ⟨compile m, encode s, stack⟩

theorem bootStep {n : Nat} (m : Machine n) (s : Fin n) (y : Bool) :
    learn (boot m s) (start (boot m s)) y =
    running m (m.step s y) [(boot m s).initial] := by
  cases y <;> simp [boot, start, learn, edit, running, install, update,
    features, block, encode, mux, Term.run, Op.apply, show max (0 : Int) 1 = 1 by decide] <;> omega

theorem runningStep {n : Nat} (m : Machine n) (s k : Fin n) (y : Bool) (st : List Net) :
    learn (boot m s) (running m k st) y =
    running m (m.step k y) st := by
  have h : features (compile m) (encode k) = encode k := rfl
  simp [learn, boot, running, h, Term.run, finiteLearn, Op.apply]
  simp [encode, edit, show max 0 (-(k.val : Int)) = 0 by omega]

theorem runningTrace {n : Nat} (m : Machine n) (s k : Fin n) (st : List Net)
    (ys : List Bool) :
    (trace score (learn (boot m s)) (running m k st) ys).1 =
    (trace m.out m.step k ys).1 := by
  induction ys generalizing k st with
  | nil => rfl
  | cons y ys ih =>
    rw [trace, trace, runningStep]
    simp only [ih]
    rw [show score (running m k st) = m.out k from finiteForecast m k]

theorem planCoverage {n : Nat} (m : Machine n) (s : Fin n) (ys : List Bool) :
    (trace score (learn (boot m s)) (start (boot m s)) ys).1 =
    (trace m.out m.step s ys).1 := by
  cases ys with
  | nil => rfl
  | cons y ys =>
    rw [trace, trace, bootStep]
    exact congrArg (List.cons (m.out s)) (runningTrace m s _ _ _)

def planTree (p : Plan) :=
  Tree.node (net p.initial) (.node (term p.gate) (.node (many net p.grow) (many net p.replace)))

def readPlan : Tree → Plan
  | .node a (.node b (.node c d)) =>
    ⟨readNet a, readTerm b, unpack readNet c, unpack readNet d⟩
  | _ => frozen ⟨[], [], lit 0, []⟩

@[simp] theorem planRound (p : Plan) : readPlan (planTree p) = p := by
  simp [planTree, readPlan, roundMany net readNet roundNet]

-- A constructive example that can outgrow every fixed width.
def patch : Net := ⟨[slot 0], [lit 1], slot 0, [slot 0]⟩
def growing : Plan := ⟨⟨[], [], lit 0, []⟩, slot 0, [patch], []⟩

theorem growOnce (s : Live) :
    (learn growing s true).model.hidden.length = s.model.hidden.length + 1 := by
  simp [learn, growing, edit, extend, install, patch, Term.run]

theorem unbounded (s : Live) (n : Nat) :
    ((List.replicate n true).foldl (learn growing) s).model.hidden.length =
      s.model.hidden.length + n := by
  induction n generalizing s with
  | zero => simp
  | succ n ih => rw [List.replicate_succ, List.foldl_cons, ih, growOnce]; omega

end MinArc.Network

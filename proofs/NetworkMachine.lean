import proofs.NetworkCode

/-!
An optional variable-time execution semantics for the same network syntax.
Zero score requests an internal clock tick. A nonzero score consumes one
observation. Timeout is explicit. No termination assumption is hidden.
-/
namespace MinArc.Network.Micro
open Term

inductive Ins (n : Nat) where
  | incA (next : Fin n)
  | incB (next : Fin n)
  | decA (zero positive : Fin n)
  | decB (zero positive : Fin n)
  | ask (guess : Bool) (no yes : Fin n)

abbrev Program (n : Nat) := Fin n → Ins n
structure State (n : Nat) where
  pc : Fin n
  a : Nat
  b : Nat

variable {n : Nat}

def signal : Ins n → Int
  | .ask g _ _ => if g then 1 else -1
  | _ => 0

def execute (s : State n) (y : Bool) : Ins n → State n
  | .incA j => ⟨j,s.a+1,s.b⟩
  | .incB j => ⟨j,s.a,s.b+1⟩
  | .decA z j => ⟨if s.a = 0 then z else j,s.a-1,s.b⟩
  | .decB z j => ⟨if s.b = 0 then z else j,s.a,s.b-1⟩
  | .ask _ l r => ⟨if y then r else l,s.a,s.b⟩

def state (s : State n) : Vec := [s.pc.val, s.a, s.b]

-- Compile conditionals as one-hot gates over an integer register.
def select (x : Term) : (k : Nat) → (Fin k → Term) → Term
  | 0, _ => lit 0
  | k+1, f => pair .add (pair .mul (indicator x k) (f (Fin.last k)))
      (select x k fun i => f i.castSucc)

theorem dispatch (v : Vec) (x : Term) (k : Nat) (f : Fin k → Term) :
    (select x k f).run v = (table x k fun i => (f i).run v).run v := by
  induction k with
  | zero => rfl
  | succ k ih => simp only [select, table, Term.run, ih]

def jump : Ins n → Term
  | .incA j | .incB j => lit j.val
  | .decA z j => mux (indicator (slot 2) 0) (lit j.val) (lit z.val)
  | .decB z j => mux (indicator (slot 3) 0) (lit j.val) (lit z.val)
  | .ask _ l r => mux (slot 0) (lit l.val) (lit r.val)

def left : Ins n → Term
  | .incA _ => pair .add (slot 2) (lit 1)
  | .decA _ _ => relu (pair .sub (slot 2) (lit 1))
  | _ => slot 2

def right : Ins n → Term
  | .incB _ => pair .add (slot 3) (lit 1)
  | .decB _ _ => relu (pair .sub (slot 3) (lit 1))
  | _ => slot 3

def synth (p : Program n) : Net :=
  ⟨[], [], table (slot 0) n (fun i => signal (p i)),
    [select (slot 1) n (fun i => jump (p i)),
     select (slot 1) n (fun i => left (p i)),
     select (slot 1) n (fun i => right (p i))]⟩

theorem output (p : Program n) (s : State n) :
    predict (synth p) (state s) = signal (p s.pc) := by
  change (table (slot 0) n _).run (state s) = _
  rw [lookup _ _ _ _ s.pc.val rfl, dif_pos s.pc.isLt]

def input (s : State n) (y : Bool) : Vec := (if y then 1 else 0) :: state s

theorem instruction (s : State n) (y : Bool) (op : Ins n) :
    [(jump op).run (input s y), (left op).run (input s y),
      (right op).run (input s y)] = state (execute s y op) := by
  cases op <;> simp only [jump, left, right, mux, Term.run, exactIndicator]
    <;> simp [execute, input, state, Term.run, Op.apply]
    <;> split <;> simp_all <;> (try split) <;> omega

theorem transition (p : Program n) (s : State n) (y : Bool) :
    update (synth p) (state s) y = state (execute s y (p s.pc)) := by
  have choose (f : Fin n → Term) :
      (select (slot 1) n f).run (input s y) = (f s.pc).run (input s y) := by
    rw [dispatch, lookup _ _ _ _ s.pc.val rfl, dif_pos s.pc.isLt]
  change [(select (slot 1) n (fun i => jump (p i))).run (input s y),
    (select (slot 1) n (fun i => left (p i))).run (input s y),
    (select (slot 1) n (fun i => right (p i))).run (input s y)] = _
  rw [choose, choose, choose, instruction]

def drive {S : Type} (out : S → Int) (step : S → Bool → S) :
    Nat → S → List Bool → Option (List Int × S)
  | _, s, [] => some ([],s)
  | 0, _, _ :: _ => none
  | fuel+1, s, y :: ys =>
    if out s = 0 then drive out step fuel (step s false) (y::ys)
    else (drive out step fuel (step s y) ys).map fun t => (out s :: t.1, t.2)

def run (p : Program n) :=
  drive (fun s : State n => signal (p s.pc)) (fun s y => execute s y (p s.pc))

theorem simulation (p : Program n) (s : State n) (ys : List Bool) (fuel : Nat) :
    drive (predict (synth p)) (update (synth p)) fuel (state s) ys =
      (run p fuel s ys).map (Prod.map id state) := by
  unfold run
  induction fuel generalizing s ys with
  | zero => cases ys <;> rfl
  | succ k ih =>
    cases ys with
    | nil => rfl
    | cons y ys =>
      rw [drive, drive, output]
      split <;> simp [transition, ih, Function.comp_def]

theorem discoverable (p : Program n) : ∃ k, synth p ∈ Code.enumerate k :=
  ⟨_, (Code.exactSearch _ _).mpr (Nat.le_refl _)⟩

end MinArc.Network.Micro

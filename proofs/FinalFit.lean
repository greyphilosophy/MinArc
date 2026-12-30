import Std
namespace MinArc.FinalFit

abbrev Vec := Fin 5 → Int
def dot (a b : Vec) :=
  a 0*b 0 + a 1*b 1 + a 2*b 2 + a 3*b 3 + a 4*b 4

-- The final component absorbs all clipping and rounding left by the route.
def features (base lexical selected memory final : Int) : Vec :=
  fun i => match i.val with
  | 0 => base
  | 1 => lexical-base
  | 2 => selected-lexical
  | 3 => memory
  | _ => final-selected-memory

def predict (a x : Vec) := max (-128) (min 128 ((dot a x + 512) / 1024))

theorem neutral (b w z m y : Int) (lo : -128 ≤ y) (hi : y ≤ 128) :
    predict (fun _ => 1024) (features b w z m y) = y := by
  change max (-128) (min 128 ((1024*b+1024*(w-b)+1024*(z-w)+1024*m+
    1024*(y-z-m)+512)/1024)) = y
  omega

def step (base : Bool) (a change : Int) :=
  let v := a + max (-256) (min 256 change)
  if base then max 768 (min 1280 v) else max 0 (min 2048 v)

def allowed (base : Bool) (a : Int) :=
  if base then 768 ≤ a ∧ a ≤ 1280 else 0 ≤ a ∧ a ≤ 2048

theorem bounded (base : Bool) (a d : Int) (h : allowed base a) :
    allowed base (step base a d) ∧ (step base a d - a).natAbs ≤ 256 := by
  cases base <;> simp [allowed,step] at * <;> omega

-- Two little-endian bytes per transmitted gain, five gains per fixed frame.
def wire (a : Nat) := (a % 256, a / 256)
theorem fixed (a : Nat) (h : a ≤ 2048) :
    (wire a).1 + 256*(wire a).2 = a ∧ (wire a).2 < 256 := by
  unfold wire
  simp only
  omega

def prune (omitted : Bool) (n : Nat) (benefit : Int) :=
  omitted || decide (benefit < (n : Int)*8*16*4096/8192)

theorem pruning (n : Nat) (b : Int) :
    prune false n b = true ↔ b < (n : Int)*64 := by
  simp [prune]
  omega

-- A gradient proposal cannot reverse its own coordinate direction under
-- clipping. Its rounded change is the input, not a real-valued gradient.
theorem direction (base : Bool) (a d : Int) (h : allowed base a) :
    (0 ≤ d → a ≤ step base a d) ∧ (d ≤ 0 → step base a d ≤ a) := by
  cases base <;> simp [allowed, step] at * <;> omega

-- Exact quadratic certificates. A joint observation uses one full feature
-- vector; a diagonal observation uses five one-coordinate rows instead.
structure Row where
  weight : Nat
  x : Vec

def form (rows : List Row) (u v : Vec) : Int :=
  (rows.map fun r => (r.weight:Int) * dot r.x u * dot r.x v).sum

def add (u v : Vec) : Vec := fun i => u i + v i

theorem dotAdd (x u v : Vec) : dot x (add u v) = dot x u + dot x v := by
  simp only [dot,add,Int.mul_add]
  omega

theorem symmetric (rows : List Row) (u v : Vec) : form rows u v = form rows v u := by
  unfold form
  apply congrArg List.sum
  apply List.map_congr_left
  intro r _
  simp only [Int.mul_assoc]
  rw [Int.mul_comm (dot r.x u)]

theorem linear (rows : List Row) (x u v : Vec) :
    form rows x (add u v) = form rows x u + form rows x v := by
  unfold form
  induction rows with
  | nil => simp
  | cons r rs ih =>
    simp only [List.map_cons,List.sum_cons]
    rw [ih,dotAdd,Int.mul_add]
    omega

theorem positive (rows : List Row) (u : Vec) : 0 ≤ form rows u u := by
  unfold form
  induction rows with
  | nil => simp
  | cons r rs ih =>
    simp only [List.map_cons,List.sum_cons]
    apply Int.add_nonneg _ ih
    rw [Int.mul_assoc]
    apply Int.mul_nonneg (Int.ofNat_nonneg _)
    rcases Int.le_total 0 (dot r.x u) with h|h
    · exact Int.mul_nonneg h h
    · exact Int.mul_nonneg_of_nonpos_of_nonpos h h

def cost (rows : List Row) (rhs d : Vec) := form rows d d - 2 * dot rhs d

-- If the normal equations hold exactly, every displacement costs its
-- nonnegative quadratic energy. Integer steps need not solve the equations.
theorem optimum (rows : List Row) (rhs d : Vec)
    (solved : ∀ v, form rows d v = dot rhs v) (e : Vec) :
    cost rows rhs (add d e) = cost rows rhs d + form rows e e ∧
    cost rows rhs d ≤ cost rows rhs (add d e) := by
  have h := positive rows e
  unfold cost
  rw [linear, symmetric rows (add d e) d, linear,
    symmetric rows (add d e) e, linear, symmetric rows e d, dotAdd, solved e]
  omega

end MinArc.FinalFit

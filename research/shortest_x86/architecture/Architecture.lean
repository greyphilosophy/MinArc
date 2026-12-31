import Std
namespace Architecture

-- Source nodes are decoded history, the in-progress prefix and bank outputs.
inductive Key where
  | constant | prefix | prefixFailures | historyPrefix
  deriving DecidableEq, Repr

structure Past where
  pre : Fin 256
  history : Nat
  failures : Nat

def route (h : Past) : Key → Nat
  | .constant => 0
  | .prefix => h.pre.val
  | .prefixFailures => (h.pre.val ^^^ h.failures) % 256
  | .historyPrefix => (h.history ^^^ h.pre.val) % 256

theorem validRoute (h : Past) (k : Key) : route h k < 256 := by
  cases k <;> simp only [route]
  · decide
  · exact h.pre.isLt
  · exact Nat.mod_lt _ (by decide)
  · exact Nat.mod_lt _ (by decide)

-- A binary prefix tree represents a byte distribution. For each encoded
-- prefix the two child counts are the masses of its disjoint continuations.
def mass : Nat → Nat → (Nat → Nat) → Nat
  | 0, p, c => c p
  | n+1, p, c => mass n (2*p) c + mass n (2*p+1) c

theorem updateMass (n p : Nat) (c : Nat → Nat) :
    mass n (2*p) c + 1 + (mass n (2*p+1) c + 1) =
    mass (n+1) p c + 2 := by rw [mass]; omega

theorem children (p : Fin 256) :
    2*p.val < 512 ∧ 2*p.val+1 < 512 := by omega

theorem centered (l r : Nat) :
    ((r : Int) - (l : Int)).natAbs < l+r+2 := by omega

-- Only edges from an earlier level can supply an input. The final layer
-- selects among score, mass and joint routes, or bypasses both.
inductive Node where
  | past | bank | distribution | correction | output
  deriving DecidableEq

def depth : Node → Nat
  | .past => 0
  | .bank | .distribution => 1
  | .correction => 2
  | .output => 3

inductive Path : Node → Node → Prop
  | edge {a b} : depth a < depth b → Path a b
  | trans {a b c} : Path a b → Path b c → Path a c

theorem forward {a b} (h : Path a b) : depth a < depth b := by
  induction h with
  | edge lt => exact lt
  | trans _ _ ih jh => exact Nat.lt_trans ih jh

theorem acyclic (n : Node) : ¬Path n n := fun h => Nat.lt_irrefl _ (forward h)

-- Adding a learned residual can distinguish two vectors after their sums
-- have become identical. An output-only calibrator must tie on these inputs.
theorem separating :
    ¬ ∃ f : Int → Int, ∀ x y : Int, f (x+y) = x+y+(x-y) := by
  rintro ⟨f,h⟩
  have a := h 0 1
  have b := h 1 0
  simp at a b
  omega

-- Learn only after the bit. Assuming each arithmetic decision inverts,
-- both causal states stay synchronized for arbitrary adaptive routing.
def train {S : Type} (step : S → Bool → S) (s : S) (bits : List Bool) :=
  bits.foldl step s

theorem lockstep {S W : Type} (encode : S → Bool → W)
    (decode : S → W → Bool) (update : S → Bool → S)
    (inv : ∀ s b, decode s (encode s b) = b) (s : S) (bs : List Bool) :
    train (fun t b => update t (decode t (encode t b))) s bs =
      train update s bs := by
  have h : (fun t b => update t (decode t (encode t b))) = update := by
    funext t b; rw [inv]
  rw [h]

-- Complete ELF bytes. Four implicit trailing zeros live in the load segment.
def price (main pic packed : Nat) := 1082 + 37781 + 4573 + main + pic + packed

theorem overhead (a b c d e f : Nat) :
    price a b c < price d e f ↔ a+b+c < d+e+f := by
  unfold price
  omega

def space : List (Nat × Nat × Nat) :=
  [(0,0,0)] ++ [1,2,3].flatMap (fun m =>
    (List.range 4).flatMap (fun k => [(m,k,0),(m,k,1)])) ++ [(4,0,0),(4,0,1)]

theorem cardinality : space.length = 27 ∧ space.Nodup := by decide

-- Incoming branches use one decoded bit each. The count for a queried
-- child is exactly the number of earlier traversals of that edge.
def child (p : Nat) (bit : Bool) := 2*p + bit.toNat

def observe (c : Nat → Nat) (edge : Nat) (i : Nat) :=
  c i + if edge = i then 1 else 0

theorem countEdges (edges : List Nat) (i : Nat) (c : Nat → Nat) :
    edges.foldl observe c i = c i + edges.count i := by
  induction edges generalizing c with
  | nil => simp
  | cons x xs ih =>
    rw [List.foldl_cons, ih, List.count_cons]
    by_cases h : x = i <;> simp [observe,h] <;> omega

theorem oneBranch (p : Nat) (b : Bool) (c : Nat → Nat) :
    observe c (child p b) (2*p) + observe c (child p b) (2*p+1) =
      c (2*p) + c (2*p+1) + 1 := by
  cases b <;> simp [observe,child] <;> omega

-- Bank scores and the prefix signal can feed the same adaptive stage.
-- Here the numerator is in fixed units, before rounding in the reader.
def width (m : Nat) := if m = 0 then 0 else if m = 1 then 1 else if m = 3 then 17 else 16
def rows (m k : Nat) := if m = 4 then 7*256 else if k = 0 then 1 else 256
def rateDen (r : Nat) := if r = 0 then 1024 else 256

theorem shapes : space.all (fun x =>
    decide (rows x.1 x.2.1 * width x.1 ≤ 28672 ∧
      (rateDen x.2.2 = 1024 ∨ rateDen x.2.2 = 256))) = true := by decide

def adjust (w error feature : Int) (rate : Nat) :=
  w + error * feature / (rateDen rate : Int)

theorem idle (w feature : Int) (rate : Nat) : adjust w 0 feature rate = w := by
  simp [adjust]

theorem rateOrder (e x : Nat) :
    adjust 0 e x 0 ≤ adjust 0 e x 1 := by
  simp [adjust,rateDen]
  have : 0 ≤ (e : Int)*x := Int.mul_nonneg (by omega) (by omega)
  omega
end Architecture

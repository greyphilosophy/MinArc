import Std
namespace Orbits

abbrev Point := Int × Int

-- Q4 coordinates. tdiv rounds toward zero like signed division in C++.
def step (c z : Point) : Point :=
  ((z.1*z.1-z.2*z.2).tdiv 16+c.1, (2*z.1*z.2).tdiv 16+c.2)

def run (c : Point) : Nat → Point → Nat × Point
  | 0, z => (0,z)
  | n+1, z =>
    if z.1*z.1+z.2*z.2 ≤ 1024 then
      let r := run c n (step c z)
      (r.1+1,r.2)
    else (0,z)

def point (h : Nat) : Point :=
  (Int.ofNat (h%32)-16, Int.ofNat (h/32%32)-16)
def julia (h : Nat) := run (-12,2) 6 (point h)
def region (h : Nat) := (run (point h) 6 (0,0)).1

theorem seedPeriod (h : Nat) : point (h%1024) = point h := by
  unfold point
  have a : h%1024%32 = h%32 := by omega
  have b : h%1024/32%32 = h/32%32 := by omega
  rw [a,b]

theorem causal (a b : Nat) (same : a%1024 = b%1024) :
    julia a = julia b ∧ region a = region b := by
  have e : point a = point b := by
    rw [← seedPeriod a, ← seedPeriod b, same]
  simp [julia,region,e]

theorem cutoff (c z : Point) (n : Nat) : (run c n z).1 ≤ n := by
  induction n generalizing z with
  | zero => simp [run]
  | succ n ih =>
    simp only [run]
    split
    · exact Nat.succ_le_succ (ih _)
    · exact Nat.zero_le _

theorem partition (h : Nat) : ∃ i : Fin 7, i.val = region h ∧
    ∀ j : Fin 7, j.val = region h → j = i := by
  exact ⟨⟨region h, Nat.lt_succ_of_le (cutoff _ _ _)⟩, rfl,
    fun _ e => Fin.ext e⟩

-- Dyadic lifting over exact integer inputs. The neural feature uses floats
-- and does not invert them. Only the original outcome must be recovered.
def liftPair (p : Point) : Point := (p.1,p.2-p.1)
def undoPair (p : Point) : Point := (p.1,p.2+p.1)
theorem lossless (xs : List Point) :
    (xs.map liftPair).map undoPair = xs := by
  induction xs with
  | nil => rfl
  | cons p xs ih => simp [liftPair,undoPair] at ih ⊢; exact ih

-- The leftmost value at each node stays intact. Each right subtree
-- stores its first value relative to the left subtree's first value.
inductive Block where
  | leaf (x : Int)
  | pair (left right : Block)

def first : Block → Int
  | .leaf x => x
  | .pair l _ => first l

def encode (base : Int) : Block → Block
  | .leaf x => .leaf (x-base)
  | .pair l r => .pair (encode base l) (encode (first l) r)

def decode (base : Int) : Block → Block
  | .leaf x => .leaf (x+base)
  | .pair l r =>
    let left := decode base l
    .pair left (decode (first left) r)

theorem recursiveResidual (base : Int) (b : Block) :
    decode base (encode base b) = b := by
  induction b generalizing base with
  | leaf => simp [encode, decode]
  | pair l r il ir => simp [encode, decode, il, ir]

def prior (slot : Nat) := (julia (slot*73)).2.1
theorem corrected (slot : Nat) (w : Int) :
    prior slot + (w-prior slot) = w := by omega

def price (main packed : Nat) := main + packed + (42267-4800) + 4573 + (18253-4) + 1080

theorem dominance (m p m' p' : Nat) :
    price m' p' < price m p ↔ m'+p' < m+p := by
  unfold price
  omega

-- Lower bound for a family of layouts sharing a coded stream.
theorem prune (m floor best : Nat) (h : best ≤ price m floor)
    (packed : Nat) (hp : floor ≤ packed) : best ≤ price m packed := by
  unfold price at *
  omega

theorem exampleOrbit : julia 0 = (1,(-12,34)) := by decide
end Orbits

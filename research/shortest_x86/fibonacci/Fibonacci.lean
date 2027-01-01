import Std
namespace FibRoute

-- Digits are least significant first. The first repeated one ends a word.
def digits (i : Fin 8) : List Bool :=
  [[true], [false,true], [false,false,true], [true,false,true],
   [false,false,false,true], [true,false,false,true],
   [false,true,false,true], [false,false,false,false,true]][i.val]!

def value (a b : Nat) : List Bool → Nat
  | [] => 0
  | x :: xs => (if x then a else 0) + value b (a+b) xs

def sparse : List Bool → Bool
  | [] | [_] => true
  | x :: y :: xs => !(x && y) && sparse (y :: xs)

theorem zeckendorf : ∀ i : Fin 8, sparse (digits i) = true ∧
    value 1 2 (digits i) = i.val + 1 := by decide

theorem unique : ∀ i j : Fin 8, digits i = digits j → i = j := by decide

def read (a b acc : Nat) (prev : Bool) : List Bool → Option (Nat × List Bool)
  | [] => none
  | x :: xs => if prev && x then some (acc,xs)
               else read b (a+b) (acc + if x then a else 0) x xs

theorem terminated : ∀ i : Fin 8, ∀ mode : Bool,
    read 1 2 0 false (digits i ++ [true,mode]) = some (i.val+1,[mode]) := by decide

def windows (s : Nat) :=
  let a := 4*s
  let b := 7*s
  let c := a+b
  let d := b+c
  let e := c+d
  [a,b,c,d,e,d+e]

theorem causal : ∀ i : Fin 8, ∀ w ∈ windows (4^i.val), 0 < w ∧ w ≤ 1048576 := by
  decide

-- The sign of the additive extrapolation selects the cheaper forecast
-- whenever the actual loss differential follows the recurrence.
theorem extrapolation (x y a b : Int) (h : a-b = x+y) :
    (if x+y > 0 then b else a) = min a b := by split <;> omega

-- A Fibonacci bracket may be discarded only under a shape hypothesis.
theorem trim (f : Nat → Nat) (u v : Nat)
    (shape : ∀ i j k, i < j → j < k → f j ≤ max (f i) (f k))
    (lt : u < v) (better : f u < f v) :
    ∀ k, v < k → f u < f k := by
  intro k hk
  have := shape u v k lt hk
  omega

theorem partition (a b : Nat) (k : Nat) (h : k < a+b) :
    k < a ∨ (a ≤ k ∧ k-a < b) := by omega

def best : List (Nat × Nat) → Nat
  | [] => 0
  | (a,b)::xs => min a b + best xs

def bill : List (Nat × Nat) → List Bool → Nat
  | [], _ => 0
  | (a,b)::xs, bits => (if bits.headD false then b else a) + bill xs bits.tail

theorem lower (xs : List (Nat × Nat)) (bits : List Bool) : best xs ≤ bill xs bits := by
  induction xs generalizing bits with
  | nil => simp [bill,best]
  | cons p xs ih =>
    obtain ⟨a,b⟩ := p
    have := ih bits.tail
    simp only [best,bill]
    split <;> omega

theorem retain (old candidate : Nat) : min old candidate ≤ old := by omega
end FibRoute

namespace FibRoute
theorem attain (xs : List (Nat × Nat)) :
    bill xs (xs.map fun p => decide (p.2 < p.1)) = best xs := by
  induction xs with
  | nil => rfl
  | cons p xs ih =>
    obtain ⟨a,b⟩ := p
    simp [bill, best, ih]
    split <;> omega
end FibRoute

namespace FibRoute
-- Uniqueness against any padded sparse five-digit expansion in this range.
def padded (i : Fin 8) := digits i ++ List.replicate (5-(digits i).length) false

theorem canonical : ∀ a b c d e : Bool, ∀ i : Fin 8,
    sparse [a,b,c,d,e] = true → value 1 2 [a,b,c,d,e] = i.val+1 →
    [a,b,c,d,e] = padded i := by
  decide

theorem trimLeft (f : Nat → Nat) (u v : Nat)
    (shape : ∀ i j k, i < j → j < k → f j ≤ max (f i) (f k))
    (lt : u < v) (better : f v < f u) :
    ∀ k, k < u → f v < f k := by
  intro k hk
  have := shape k u v hk lt
  omega

-- Even on many-valley data, completing the complementary search is exact.
theorem complete (f : Nat → Nat) (probes rest : List Nat) (n m : Nat)
    (cover : ∀ k, k < n → k ∈ probes ∨ k ∈ rest)
    (hp : ∀ k ∈ probes, m ≤ f k) (hr : ∀ k ∈ rest, m ≤ f k) :
    ∀ k, k < n → m ≤ f k := by
  intro k hk
  exact (cover k hk).elim (hp k) (hr k)
end FibRoute

import Init

namespace NeuralGrouping

-- Integer likelihood numerators for a fixed sequence of already computed
-- decisions. Each denominator is 65536. No claim about final coder rounding.
def likelihood : List Nat → Nat
  | [] => 1
  | x :: xs => x * likelihood xs

theorem fixedPermutation {xs ys : List Nat} (h : xs.Perm ys) :
    likelihood xs = likelihood ys := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [likelihood, ih]
  | swap => simp [likelihood, Nat.mul_left_comm]
  | trans _ _ i j => exact i.trans j

-- The first group contains band 0. Bits 1, 2 and 3 freely assign the
-- remaining bands, so these canonical masks cover every unordered split.
def route (mask p : Nat) : Nat :=
  let gap := if p < 16384 then p else 32767 - p
  mask / 2^(gap / 4096) % 2

def masks : List Nat := [0, 2, 4, 6, 8, 10, 12, 14]

theorem complete (a b c : Bool) :
    ∃ m ∈ masks, route m 0 = 0 ∧ route m 4096 = a.toNat ∧
      route m 8192 = b.toNat ∧ route m 12288 = c.toNat := by
  cases a <;> cases b <;> cases c <;> decide

-- Exact signed truncation towards zero used by routing.h. The example
-- uses 32 earlier ones in band 1. Band 3 shares their history under
-- mask 10 and is separate under mask 2.
def trainOne (p : Nat) (e : Int) : Int :=
  max (-536870912) (min 536870912
    (e + (if p < 16384 then 32768 - (p : Int) else (p : Int) - 32768)))

def afterOnes (p : Nat) : Nat → Int
  | 0 => 0
  | n+1 => trainOne p (afterOnes p n)

def adjusted (p : Nat) (e : Int) : Int :=
  let step := ((e.tdiv 131072) * p * (32767 - (p : Int))).tdiv 1073741824
  if p < 16384 then (p : Int) + step else (p : Int) - step

def nextMass (mask : Nat) : Int :=
  let error := if route mask 4096 = route mask 12288 then afterOnes 4096 32 else 0
  2 * adjusted 12288 error + 1

set_option maxRecDepth 8192 in
theorem contextSensitive :
    nextMass 10 = 24579 ∧ nextMass 2 = 24577 ∧ nextMass 2 < nextMass 10 := by
  decide

-- Lossless byte pricing. Any stream boundaries and route constants
-- are compiled into the packed reader. The fixed tail is shared.
def cost (main packed : Nat) := 61369 + main + packed

theorem profitable (oldMain oldPacked main packed : Nat) :
    cost main packed < cost oldMain oldPacked ↔
    (oldMain : Int) - main > (packed : Int) - oldPacked := by
  unfold cost
  omega

-- Prefix lengths are monotone because the packer only appends bytes.
theorem insufficient (incumbent main emitted remaining : Nat)
    (stop : incumbent - (61369 + main) ≤ emitted) :
    incumbent ≤ cost main (emitted + remaining) := by
  unfold cost
  omega

-- For a nonempty menu seeded with an available executable, folding
-- minimum both attains a feasible cost and dominates every candidate.
theorem optimal (seed : Nat) (xs : List Nat) :
    let best := xs.foldl min seed
    best ∈ seed :: xs ∧ ∀ x ∈ seed :: xs, best ≤ x := by
  induction xs generalizing seed with
  | nil => simp
  | cons a xs ih =>
    obtain ⟨hit, bound⟩ := ih (min seed a)
    simp only [List.foldl_cons, List.mem_cons] at *
    constructor
    · rcases hit with h | h
      · rw [h]
        omega
      · exact Or.inr (Or.inr h)
    · intro x hx
      have le := bound (min seed a) (Or.inl rfl)
      rcases hx with h | h | h
      · omega
      · omega
      · exact bound x (Or.inr h)

end NeuralGrouping

import Std
namespace Omit

-- Given the first slot and exclusive end from the earlier CODE 0 table.
def fields (first stop : Nat) := (8*first, stop-first)
theorem recover (first stop : Nat) (ordered : first ≤ stop) :
    let pair := fields first stop
    pair.1 / 8 = first ∧ pair.1 / 8 + pair.2 = stop := by
  simp [fields]; omega

def split (n : Nat) := (n/256, n%256)
theorem fits (first stop : Nat) (h : first ≤ stop) (bound : stop ≤ 450) :
    ∀ x ∈ [(fields first stop).1,(fields first stop).2],
      (split x).1 < 256 ∧ (split x).1*256+(split x).2=x := by
  simp [fields,split]
  omega

theorem operand (n : Nat) (checked : n % 8 = 2) :
    n / 8 * 8 + 2 = n := by omega

-- A skipped label leaves interval state alone, while training as usual.
def step {A B : Type} (train : A → Bool → A) (readBit : B → Bool × B)
    (a : A) (b : B) (hint : Option Bool) :=
  let pair := match hint with
    | none => readBit b
    | some y => (y,b)
  (train a pair.1,pair.2)
theorem omitted {A B : Type} (train : A → Bool → A) (readBit : B → Bool × B)
    (a : A) (b : B) (hint actual : Bool) (checked : hint = actual) :
    step train readBit a b (some hint) = (train a actual,b) := by
  subst hint
  rfl
end Omit
namespace Omit
def price (reader main : Nat) := 1102 + reader + main + 4628 + 37781 + 18275
def prices := [price 13127 496757, price 13217 496713, price 13188 496723, price 13268 496679]
theorem minimum : 571670 ∈ prices ∧ ∀ n ∈ prices, 571670 ≤ n := by decide
end Omit

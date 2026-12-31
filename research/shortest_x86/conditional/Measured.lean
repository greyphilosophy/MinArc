import Std
namespace Conditional
def cost (p : Nat × Nat) := 1089 + p.1 + p.2 + 37781 + 4573 + 18275 - 4
def offers : List (Nat × Nat) := [(13211, 496410), (13246, 496400), (13244, 496404), (13237, 496404), (13496, 496284), (13543, 496274), (13211, 496410), (13209, 496410), (13212, 496410), (13208, 496410)]
theorem measured : (∃ p ∈ offers, cost p = 571332) ∧
    (∀ p ∈ offers, 571332 ≤ cost p) := by decide
end Conditional

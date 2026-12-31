import Init
namespace Layout

def price (packed : Nat) := 1080 + 37781 + 496256 + 4573 + 18249 + packed

theorem fixedTail (p q : Nat) :
    price p ≤ price q ↔ p ≤ q := by unfold price; omega

theorem target (p : Nat) :
    price p + 15 ≤ price 13305 ↔ p ≤ 13290 := by unfold price; omega

-- Enumerating all choices of the four compiler switches.
def mask (a b c d : Nat) := a + 2*b + 4*c + 8*d
theorem covers (n : Nat) (h : n < 16) :
    mask (n%2) (n/2%2) (n/4%2) (n/8%2) = n := by
  unfold mask
  omega

theorem unique (a b c d : Nat) (ha : a < 2) (hb : b < 2)
    (hc : c < 2) (hd : d < 2) :
    let n := mask a b c d
    n < 16 ∧ n%2 = a ∧ n/2%2 = b ∧ n/4%2 = c ∧ n/8%2 = d := by
  dsimp [mask]
  omega

end Layout

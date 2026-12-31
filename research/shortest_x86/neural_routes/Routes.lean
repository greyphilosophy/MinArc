namespace NeuralRoutes

-- A 15-bit prediction represents an odd numerator over 65536.
def oddMass (p : Nat) := 2*p+1
def mixture (w p q : Nat) := ((4096-w)*p + w*q + 2048)/4096
def posterior (a b : Nat) := 1 + (4094*a + (a+b)/2)/(a+b)

theorem memberBound (n ones mid : Nat) (hn : n < 1024)
    (ho : ones ≤ n) (hm : mid ≤ 32640) :
    (ones*32768 + 16*mid + n/2)/(n+16) < 32768 ∧
    ones*32768 + 16*mid + n/2 < 2^32 := by
  constructor
  · apply (Nat.div_lt_iff_lt_mul (by omega : 0 < n+16)).mpr
    omega
  · omega

theorem normalized (p : Nat) (hp : p < 32768) :
    0 < oddMass p ∧ oddMass p < 65536 ∧
    oddMass p + oddMass (32767-p) = 65536 := by
  unfold oddMass
  omega

theorem safeMix (w p q : Nat) (hw : w ≤ 4096) (hp : p < 32768) (hq : q < 32768) :
    mixture w p q < 32768 ∧ (4096-w)*p + w*q + 2048 < 2^32 := by
  have a := Nat.mul_le_mul_left (4096-w) (show p ≤ 32767 by omega)
  have b := Nat.mul_le_mul_left w (show q ≤ 32767 by omega)
  unfold mixture
  omega

-- Mixing odd numerators then rounding to the odd grid has at most one
-- numerator unit of error, including at the two extreme bins.
theorem rounding (w p q : Nat) (hw : w ≤ 4096) :
    let exact := (4096-w)*oddMass p + w*oddMass q
    let coded := 4096*oddMass (mixture w p q)
    exact ≤ coded + 4096 ∧ coded ≤ exact + 4096 := by
  simp only [mixture, oddMass, Nat.mul_add, Nat.mul_one, ← Nat.mul_assoc]
  rw [Nat.mul_comm (4096-w) 2, Nat.mul_comm w 2]
  simp only [Nat.mul_assoc]
  omega

theorem safeUpdate (a b : Nat) (ha : 0 < a) (hb : 0 < b)
    (ca : a ≤ 4096*65535) (cb : b ≤ 4096*65535) :
    1 ≤ posterior a b ∧ posterior a b ≤ 4095 ∧
    a+b < 2^32 ∧ 4094*a+(a+b)/2 < 2^64 := by
  have h : (4094*a+(a+b)/2)/(a+b) < 4095 := by
    apply (Nat.div_lt_iff_lt_mul (by omega : 0 < a+b)).mpr
    omega
  unfold posterior
  generalize (4094*a+(a+b)/2)/(a+b) = v at *
  omega

theorem indexBound (p m r k : Nat) (hp : p < 32768) (hm : m < 3)
    (hr : r < 3) (hk : k < 8) :
    p/256 + 128*(m+3*r) < 1152 ∧
    p/256 + 128*(m+3*r) + 1152*k < 9216 := by omega

theorem retain (base extension : Nat) : min base extension ≤ base :=
  Nat.min_le_left _ _

end NeuralRoutes

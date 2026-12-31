namespace Levin

-- Give the root 2^depth selector slots. A stop consumes half the
-- remaining slots. Each leaf has 4096 equally sized outcome slots.
def mass (p : Nat) : List Nat → Nat
  | [] => p
  | q :: qs => 2 ^ qs.length * p + mass q qs

theorem normalization (p : Nat) (qs : List Nat)
    (hp : p ≤ 4096) (hs : ∀ q ∈ qs, q ≤ 4096) :
    mass p qs + mass (4096-p) (qs.map (4096-·)) = 2^qs.length * 4096 := by
  induction qs generalizing p with
  | nil => simp [mass]; omega
  | cons q qs ih =>
    have h := ih q (hs q (by simp)) (fun r hr => hs r (by simp [hr]))
    have e := congrArg (fun n => 2^qs.length * n)
      (show p + (4096-p) = 4096 by omega)
    simp only [Nat.mul_add] at e
    simp only [mass, List.map_cons, List.length_map, List.length_cons,
      Nat.pow_succ, Nat.mul_assoc, Nat.mul_left_comm 2  _ 4096]
    simp only [Nat.mul_comm 2 4096, ← Nat.mul_assoc, Nat.mul_two]
    omega

-- Distinct prefix paths with the same output pool their reserved slots.
theorem equivalent (a b p : Nat) :
    a*p + b*p = (a+b)*p := (Nat.add_mul a b p).symm

theorem splitIdentical (p : Nat) : mass p [p] = 2*p := by
  simp [mass, Nat.two_mul]

-- Native recursion rounds half up at each branch, not once at the root.
def mix (p : Nat) : List Nat → Nat
  | [] => p
  | q :: qs => (p + mix q qs + 1)/2

theorem support (p : Nat) (qs : List Nat) (hp : 1 ≤ p ∧ p ≤ 4095)
    (hs : ∀ q ∈ qs, 1 ≤ q ∧ q ≤ 4095) :
    1 ≤ mix p qs ∧ mix p qs ≤ 4095 := by
  induction qs generalizing p with
  | nil => exact hp
  | cons q qs ih =>
    have h := ih q (hs q (by simp)) (fun r hr => hs r (by simp [hr]))
    rw [mix]
    omega

-- A checkable bound on the difference between integer and exact pooling.
theorem rounding (p : Nat) (qs : List Nat) :
    mass p qs ≤ 2^qs.length * mix p qs ∧
    2^qs.length * mix p qs < mass p qs + 2^qs.length := by
  induction qs generalizing p with
  | nil => simp [mass, mix]
  | cons q qs ih =>
    have h := ih q
    have upper := Nat.mul_le_mul_left (2^qs.length)
      (show 2*((p+mix q qs+1)/2) ≤ p+mix q qs+1 by omega)
    have lower := Nat.mul_le_mul_left (2^qs.length)
      (show p+mix q qs ≤ 2*((p+mix q qs+1)/2) by omega)
    simp only [Nat.mul_add, Nat.mul_one] at upper lower
    simp only [mass, mix, List.length_cons, Nat.pow_succ, Nat.mul_assoc]
    rw [Nat.mul_two (2^qs.length)]
    omega

-- Screening may permute trials without changing the certified minimum.
def Best (v : Nat) (xs : List Nat) := v ∈ xs ∧ ∀ x ∈ xs, v ≤ x

theorem reorder {xs ys : List Nat} (h : xs.Perm ys) (v : Nat) :
    Best v xs ↔ Best v ys := by
  simp only [Best, h.mem_iff]

theorem obligation (control packet overhead : Nat) :
    packet + overhead < control ↔
    packet < control ∧ overhead < control - packet := by omega

-- At a common dyadic denominator the heaviest description is the shortest.
-- A finite class of n descriptions can multiply its mass by at most n.
theorem classBounds (w : Nat) (ws : List Nat) (mem : w ∈ ws)
    (top : ∀ x ∈ ws, x ≤ w) :
    w ≤ ws.sum ∧ ws.sum ≤ ws.length * w := by
  constructor
  · clear top
    induction ws with
    | nil => simp at mem
    | cons x xs ih =>
      simp only [List.mem_cons] at mem
      rw [List.sum_cons]
      rcases mem with eq | tail
      · omega
      · have := ih tail
        omega
  · clear mem
    induction ws with
    | nil => simp
    | cons x xs ih =>
      have hx := top x (by simp)
      have ht := ih (fun a ha => top a (by simp [ha]))
      rw [List.sum_cons, List.length_cons, Nat.succ_mul]
      omega

end Levin

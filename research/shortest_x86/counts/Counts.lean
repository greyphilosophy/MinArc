import Std
namespace Moving

-- Sliding a fixed-width window. Equality is over exact counts.
theorem slide (old new departing incoming : Int)
    (h : new = old - departing + incoming) :
    new - old + departing = incoming := by omega

theorem nested (recent previous total : Nat) (h : total = recent + previous) :
    total - recent = previous ∧
    (recent : Int) - (total - recent : Nat) = 2 * (recent : Int) - total := by omega

-- Tight feasible interval for the number in an arbitrary subregion.
theorem region (n k width x : Nat) (hw : width ≤ n) :
    (x ≤ width ∧ x ≤ k ∧ k-x ≤ n-width) ↔
    (k-(n-width) ≤ x ∧ x ≤ min k width) := by omega

theorem force (n k y rest : Nat) (h : rest ≤ n) (b : y ≤ 1)
    (eq : k = y+rest) : (k = 0 → y = 0) ∧ (k = n+1 → y = 1) := by omega

-- q is a rounded numerator with denominator d, ties upward.
def bin (n d q k : Nat) := 2*q*n ≤ 2*k*d+n ∧ 2*k*d+n < 2*q*n+2*n

theorem precise (n d q a b : Nat) (hd : n ≤ d)
    (ha : bin n d q a) (hb : bin n d q b) : a = b := by
  unfold bin at *
  have lt : ∀ x y : Nat, x < y → 2*x*d+2*d ≤ 2*y*d := by
    intro x y h
    have z := Nat.mul_le_mul_right d (show 2*x+2 ≤ 2*y by omega)
    rw [Nat.add_mul] at z
    exact z
  rcases Nat.lt_trichotomy a b with h|h|h
  · have := lt a b h
    omega
  · exact h
  · have := lt b a h
    omega

-- Increasing byte order is colex order on the set of bit positions.
def weight (x : Nat) := ((List.range 8).filter fun j => x.testBit j).length
def members (k : Nat) := (List.range 256).filter fun v => weight v == k

theorem lookup (x : Nat) (l : List Nat) (h : x ∈ l) :
    l[l.idxOf x]? = some x := by
  induction l with
  | nil => simp at h
  | cons y ys ih =>
    by_cases eq : y = x
    · subst y
      simp
    · have hm : x ∈ ys := by simpa [Ne.symm eq] using h
      simpa [List.idxOf_cons,cond_eq_if,eq] using ih hm

theorem unrank (x : Nat) (h : x < 256) :
    (members (weight x))[(members (weight x)).idxOf x]? = some x := by
  have hx : x ∈ members (weight x) := by simp [members,h]
  exact lookup x _ hx

-- One Laplace update increases mass on the observed outcome (cross products).
theorem learn (hits misses : Nat) :
    (hits+2)*(hits+misses+2) = (hits+1)*(hits+misses+3) + (misses+1) := by
  simp only [Nat.mul_add,Nat.add_mul,Nat.mul_one,Nat.one_mul,Nat.mul_succ]
  omega

def gf : Nat → Nat → Nat → Nat
  | 0, _, _ => 0
  | r+1, a, b =>
    (if b % 2 = 1 then a else 0) ^^^
      gf r ((2*a) ^^^ (if a ≥ 128 then 285 else 0)) (b/2)

-- The same finite field and locators as direct.c.
theorem uniqueLocators :
    ∀ e : Fin 255, ∀ i j : Fin 16,
      gf 8 (i.val+1) (e.val+1) = gf 8 (j.val+1) (e.val+1) → i = j := by
  native_decide

-- The RS locator is unique for one nonzero error under injective scaling.
theorem locate (scale : Nat → Nat) (inj : ∀ i j, i < 16 → j < 16 →
    scale i = scale j → i = j) (i j t : Nat) (hi : i < 16) (hj : j < 16)
    (a : scale i = t) (b : scale j = t) : i = j :=
  inj i j hi hj (a.trans b.symm)

theorem preserve (old candidate : Nat) : min old candidate ≤ old := Nat.min_le_left _ _
end Moving

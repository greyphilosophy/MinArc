import Std

namespace MinArc.LogOracle

-- Exact integer masses with a common denominator per decision.
-- Base p > 0, endpoint displacement d ≤ p. Even an oracle can get at
-- most p+d. The product of the two endpoint masses is p²-d².
theorem young (a b : Nat) : 2*(a*b) ≤ a*a+b*b := by
  by_cases h : a ≤ b
  · obtain ⟨c,rfl⟩ := Nat.exists_eq_add_of_le h
    simp only [Nat.add_mul,Nat.mul_add,Nat.mul_comm c a]
    omega
  · obtain ⟨c,rfl⟩ := Nat.exists_eq_add_of_le (show b ≤ a by omega)
    simp only [Nat.add_mul,Nat.mul_add,Nat.mul_comm c b]
    omega

theorem tangent (p d m : Nat) :
    4*m*(p+d)*p ≤ (4*m+1)*(p*p + m*(d*d)) := by
  have h := young p (2*(m*d))
  rw [show 2*(p*(2*(m*d))) = 4*m*d*p by
        rw [show 4 = 2*2 by decide]; ac_rfl,
      show 2*(m*d)*(2*(m*d)) = 4*m*(m*(d*d)) by
        rw [show 4 = 2*2 by decide]; ac_rfl] at h
  rw [Nat.mul_add, Nat.add_mul, Nat.add_mul, Nat.one_mul, Nat.mul_add,
      Nat.mul_assoc (4*m) p p]
  omega

theorem inverseBernoulli (t y b m : Nat) (hb : b+y=t) :
    (t+m*y)*b^m ≤ t*t^m := by
  induction m with
  | zero => simp
  | succ m ih =>
    have h : (t+(m+1)*y)*b ≤ (t+m*y)*t := by
      rw [Nat.succ_mul, ← Nat.add_assoc, Nat.add_mul (t+m*y)]
      calc
        _ ≤ (t+m*y)*b + (t+m*y)*y := by
          rw [Nat.mul_comm y b]
          exact Nat.add_le_add_left (Nat.mul_le_mul_right y (by omega)) _
        _ = _ := by rw [← Nat.mul_add, hb]
    rw [Nat.pow_succ', Nat.pow_succ]
    calc
      _ = ((t+(m+1)*y)*b)*b^m := by ac_rfl
      _ ≤ ((t+m*y)*t)*b^m := Nat.mul_le_mul_right _ h
      _ = (t+m*y)*b^m*t := by ac_rfl
      _ ≤ _ := by rw [← Nat.mul_assoc t]; exact Nat.mul_le_mul_right _ ih

theorem oneStep (p d m : Nat) (hp : 0 < p) (hd : d ≤ p) :
    (4*m)*((p+d)*((p+d)*(p-d))^m) ≤ (4*m+1)*(p*(p*p)^m) := by
  have eq : (p+d)*(p-d)+d*d=p*p := by
    rw [Nat.mul_sub,Nat.add_mul,Nat.add_mul,Nat.mul_comm d p]
    have h := Nat.mul_le_mul hd hd
    omega
  have h := inverseBernoulli (p*p) (d*d) ((p+d)*(p-d)) m eq
  apply Nat.le_of_mul_le_mul_right _ hp
  calc
    _ = 4*m*(p+d)*p*((p+d)*(p-d))^m := by ac_rfl
    _ ≤ (4*m+1)*(p*p+m*(d*d))*((p+d)*(p-d))^m :=
      Nat.mul_le_mul_right _ (tangent p d m)
    _ ≤ (4*m+1)*(p*p*(p*p)^m) := by
      rw [Nat.mul_assoc]; exact Nat.mul_le_mul_left _ h
    _ = _ := by ac_rfl

structure Step where
  p : Nat
  d : Nat
  safe : d < p

def product (f : Step → Nat) : List Step → Nat
  | [] => 1
  | x::xs => f x * product f xs

abbrev upper := product (fun x => x.p+x.d)
abbrev base := product Step.p
abbrev endpoints := product (fun x => (x.p+x.d)*(x.p-x.d))

theorem endpointPositive (xs : List Step) : 0 < endpoints xs := by
  induction xs with
  | nil => exact Nat.zero_lt_one
  | cons x xs ih =>
    have h := x.safe
    exact Nat.mul_pos (Nat.mul_pos (by omega : 0 < x.p+x.d) (by omega : 0 < x.p-x.d)) ih

-- Coupled updates are allowed provided they stay in the original envelope.
theorem dominated (xs : List Step) (f : Step → Nat)
    (h : ∀ x ∈ xs, f x ≤ x.p+x.d) : product f xs ≤ upper xs := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    exact Nat.mul_le_mul (h x (by simp)) (ih (fun j hj => h j (by simp [hj])))

theorem aggregate (xs : List Step) (m k : Nat)
    (budget : (4*m+1)^k ≤ 2*(4*m)^k) (hm : 0 < m) :
    (upper xs * (endpoints xs)^m)^k ≤
      2^xs.length * (base xs * (base xs*base xs)^m)^k := by
  induction xs with
  | nil => simp [upper,base,endpoints,product]
  | cons x xs ih =>
    have hx := x.safe
    have a := Nat.pow_le_pow_left (oneStep x.p x.d m (by omega) (by omega)) k
    rw [Nat.mul_pow, Nat.mul_pow (4*m+1)] at a
    have b := Nat.le_trans a (Nat.mul_le_mul_right _ budget)
    rw [Nat.mul_comm 2, Nat.mul_assoc] at b
    have c := Nat.le_of_mul_le_mul_left b (Nat.pow_pos (by omega))
    simp only [upper,base,endpoints,product,List.length_cons] at ih ⊢
    rw [Nat.mul_pow _ _ m, Nat.mul_mul_mul_comm, Nat.mul_pow _ _ k,
        Nat.pow_succ', Nat.mul_mul_mul_comm x.p (product Step.p xs),
        Nat.mul_pow (x.p*x.p) _ m, Nat.mul_mul_mul_comm x.p (product Step.p xs),
        Nat.mul_pow (x.p * (x.p*x.p)^m) _ k]
    have out := Nat.mul_le_mul c ih
    rw [Nat.mul_mul_mul_comm 2] at out
    exact out

-- A paired endpoint deficit of at most s/g bits means
-- (base²/endpoints)^g ≤ 2^s. No floating-point arithmetic enters this proof.
theorem ceiling (xs : List Step) (m k s g bits : Nat)
    (budget : (4*m+1)^k ≤ 2*(4*m)^k) (hm : 0 < m)
    (hk : 0 < k) (hg : 0 < g)
    (evidence : (base xs*base xs)^g ≤ 2^s * (endpoints xs)^g)
    (cost : xs.length*g+s*(m*k) ≤ bits*(k*g)) :
    upper xs ≤ 2^bits * base xs := by
  have a := Nat.pow_le_pow_left (aggregate xs m k budget hm) g
  rw [← Nat.pow_mul, Nat.mul_pow, ← Nat.pow_mul, Nat.mul_pow (2^xs.length), ← Nat.pow_mul, ← Nat.pow_mul, Nat.mul_pow (base xs), ← Nat.pow_mul, ← Nat.mul_assoc m] at a
  have b := Nat.pow_le_pow_left evidence (m*k)
  rw [Nat.mul_pow (2^s), ← Nat.pow_mul, ← Nat.pow_mul, ← Nat.pow_mul,
      Nat.mul_comm g (m*k)] at b
  have c := Nat.le_trans a (Nat.mul_le_mul_left _ (Nat.mul_le_mul_left _ b))
  have d := Nat.le_of_mul_le_mul_right
    (show upper xs^(k*g) * endpoints xs^(m*k*g) ≤
      (2^(xs.length*g+s*(m*k))*base xs^(k*g)) * endpoints xs^(m*k*g) by
        rw [Nat.pow_add]
        exact Nat.le_trans c (Nat.le_of_eq (by ac_rfl)))
    (Nat.pow_pos (endpointPositive xs))
  have h := Nat.le_trans d (Nat.mul_le_mul_right _ (Nat.pow_le_pow_right (by decide : 0 < 2) cost))
  rw [Nat.pow_mul 2 bits, ← Nat.mul_pow] at h
  apply Nat.le_of_not_lt
  intro contra
  exact Nat.not_lt_of_ge h (Nat.pow_lt_pow_left contra (Nat.ne_of_gt (Nat.mul_pos hk hg)))

set_option exponentiation.threshold 16000

theorem book1 (xs : List Step) (length : xs.length ≤ 1843531)
    (evidence : (base xs*base xs)^1000 ≤ 2^12726 * endpoints xs^1000) :
    upper xs ≤ 2^5817 * base xs := by
  apply ceiling xs 230 638 12726 1000 5817 (by decide +kernel) (by decide)
    (by decide) (by decide) evidence
  omega

theorem obj2 (xs : List Step) (length : xs.length ≤ 537523)
    (evidence : (base xs*base xs)^1000 ≤ 2^3450 * endpoints xs^1000) :
    upper xs ≤ 2^1636 * base xs := by
  apply ceiling xs 238 660 3450 1000 1636 (by decide +kernel) (by decide)
    (by decide) (by decide) evidence
  omega

theorem pic (xs : List Step) (length : xs.length ≤ 244861)
    (evidence : (base xs*base xs)^1000 ≤ 2^615 * endpoints xs^1000) :
    upper xs ≤ 2^467 * base xs := by
  apply ceiling xs 379 1051 615 1000 467 (by decide +kernel) (by decide)
    (by decide) (by decide) evidence
  omega

-- Both outcomes are ones. Masses out of 1000 are 500+25a and 100-8a.
-- At a=1 squared error is smaller, but a=-1 gives greater likelihood.
theorem rankingConflict :
    475^2 + 908^2 < 525^2 + 892^2 ∧ 525*92 < 475*108 := by decide

-- On every rational grid a=t/q, the optima are opposite endpoints.
-- Expanded squared error and likelihood, scaled by (1000q)^2.
def squareLoss (q t : Int) := 1060000*(q*q) - 10600*(q*t) + 689*(t*t)
def likelihood (q t : Int) := 50000*(q*q) - 1500*(q*t) - 200*(t*t)

theorem gridConflict (q t : Int) (hq : 0 < q) (lo : -q ≤ t) (hi : t ≤ q) :
    squareLoss q q ≤ squareLoss q t ∧ likelihood q t ≤ likelihood q (-q) := by
  have a := Int.mul_nonneg (show 0 ≤ q-t by omega) (show 0 ≤ q-t by omega)
  have b := Int.mul_nonneg (show 0 ≤ q+t by omega) (show 0 ≤ q+t by omega)
  have c := Int.mul_le_mul_of_nonneg_left hi (show 0 ≤ q by omega)
  have d := Int.mul_le_mul_of_nonneg_left lo (show 0 ≤ q by omega)
  simp only [squareLoss, likelihood, Int.sub_mul, Int.mul_sub, Int.add_mul,
    Int.mul_add, Int.mul_comm t q, Int.neg_mul, Int.mul_neg, Int.neg_neg] at a b d ⊢
  omega

end MinArc.LogOracle

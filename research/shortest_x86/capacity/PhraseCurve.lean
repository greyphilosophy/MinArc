import Std
namespace MinArc.Inverse

-- A source leaf of mass m is split into two children. Prices may be
-- arbitrary rank costs. Include all changed prices in the replacement cost.
def splitCost (a b p q overhead : Nat) := a*p + b*q + overhead

-- For a fixed mass and a cheaper left child, assigning more mass to
-- that child minimizes the post-expansion charge.
theorem expand (a b c d p q overhead : Nat)
    (same : a+b = c+d) (cheap : p ≤ q) (more : c ≤ a) :
    splitCost a b p q overhead ≤ splitCost c d p q overhead := by
  have hd : d = (a-c)+b := by omega
  have ha : a = c+(a-c) := by omega
  have h := Nat.mul_le_mul_left (a-c) cheap
  unfold splitCost
  rw [hd, Nat.add_mul, ha, Nat.add_mul]
  have he : c+(a-c)-c = a-c := by omega
  rw [he]
  omega

-- Kraft units at a common maximum depth. Replacing one leaf with
-- two children preserves completeness at every finite depth.
def mass (depth : Nat) (lengths : List Nat) :=
  (lengths.map fun l => 2^(depth-l)).sum

theorem kraft (d l : Nat) (h : l < d) (ls : List Nat) :
    mass d (l::ls) = mass d ((l+1)::(l+1)::ls) := by
  simp only [mass, List.map_cons, List.sum_cons]
  rw [show d-l = d-(l+1)+1 by omega, Nat.pow_succ]
  omega

set_option maxRecDepth 4096 in
example : mass 11 (List.replicate 16 5 ++ List.replicate 64 8 ++
    List.replicate 512 11) = 2048 := by
  decide

abbrev Bytes := List UInt8
def decode (d : Nat → Bytes) (s : List Nat) := s.flatMap d
def attainable (d : Nat → Bytes) (x : Bytes) (bag : List Nat) :=
  ∃ s, s.Perm bag ∧ decode d s = x

-- The bag specifies an exact histogram, including ties.
theorem histogram (d : Nat → Bytes) (x : Bytes) (bag : List Nat)
    (ne : bag ≠ []) :
    attainable d x bag ↔ ∃ i rest y, (i::rest).Perm bag ∧
      x = d i ++ y ∧ attainable d y rest := by
  constructor
  · rintro ⟨s,h,rfl⟩
    cases s with
    | nil => exact absurd (List.Perm.nil_eq h).symm ne
    | cons i s => exact ⟨i,s,decode d s,h,rfl,s,List.Perm.refl _,rfl⟩
  · rintro ⟨i,rest,y,h,rfl,s,hs,rfl⟩
    exact ⟨i :: s,(hs.cons i).trans h,rfl⟩

-- Savings if a removed token has an alternative parse. Shared context
-- changes must be included in the respective residual costs.
theorem remove (uses price extra header before afterCost : Nat)
    (stable : afterCost ≤ before) (saving : uses*extra < header) :
    afterCost + uses*(price+extra) < before + uses*price + header := by
  rw [Nat.mul_add]
  omega

-- Arbitrary position-dependent prices on the frozen neural trace.
inductive Parse (edge : Nat → Nat → Nat → Prop) (n : Nat) : Nat → Nat → Prop
| done : Parse edge n n 0
| step {i j p c} : edge i j p → Parse edge n j c → Parse edge n i (p+c)

theorem residual {edge : Nat → Nat → Nat → Prop} {n i cost : Nat}
    (v : Nat → Nat) (endCost : v n = 0)
    (bound : ∀ a b p, edge a b p → v a ≤ p + v b)
    (path : Parse edge n i cost) : v i ≤ cost := by
  induction path with
  | done => omega
  | step h _ ih => exact Nat.le_trans (bound _ _ _ h) (Nat.add_le_add_left ih _)

-- Each new definition may reference only previously expanded entries.
def extend (d : Nat → Bytes) (fresh : Nat) (rhs : List Nat) (i : Nat) :=
  if i = fresh then decode d rhs else d i

theorem recursive (d : Nat → Bytes) (fresh : Nat) (rhs s : List Nat)
    (old : ∀ i ∈ s, i < fresh) :
    decode (extend d fresh rhs) (fresh :: s) = decode d (rhs ++ s) := by
  simp only [decode, List.flatMap_cons, List.flatMap_append]
  have eq : extend d fresh rhs fresh = decode d rhs := if_pos rfl
  rw [eq]
  congr 1
  induction s with
  | nil => rfl
  | cons i s ih =>
    have lt := old i (by simp)
    have hi : extend d fresh rhs i = d i := if_neg (Nat.ne_of_lt lt)
    simp only [List.flatMap_cons, hi]
    rw [ih (fun j hj => old j (by simp [hj]))]

-- Number of accepted alternating moves is bounded by starting bytes.
theorem decreases (size : Nat → Nat) (k : Nat)
    (h : ∀ i < k, size (i+1) < size i) : size k + k ≤ size 0 := by
  induction k with
  | zero => simp
  | succ k ih =>
    have := ih fun i hi => h i (by omega)
    have := h k (by omega)
    omega

-- Family bound when every parse covers n bytes with phrases of width
-- at most w and each reference costs at least p units.
theorem lower (n w count p header payload best : Nat)
    (cover : n ≤ count*w) (charge : count*p ≤ payload)
    (cut : best*w ≤ header*w + n*p) (pos : 0 < w) :
    best ≤ header + payload := by
  have h := Nat.mul_le_mul_right p cover
  rw [Nat.mul_right_comm count w p] at h
  apply Nat.le_of_mul_le_mul_right _ pos
  rw [Nat.add_mul]
  exact Nat.le_trans cut (Nat.add_le_add_left (Nat.le_trans h (Nat.mul_le_mul_right w charge)) _)

end MinArc.Inverse

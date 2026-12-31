import Init

/- Exact finite Shannon calculus. A cost is log₂(top / bottom) bits.
   Keeping the ratio preserves fractional bits under composition.
   A positive numerator over zero denotes infinite cost. -/
namespace Shannon

structure Cost where
  top : Nat
  bottom : Nat
  deriving Repr, DecidableEq

def Cost.plus (x y : Cost) : Cost := ⟨x.top*y.top, x.bottom*y.bottom⟩
def Cost.same (x y : Cost) := x.top*y.bottom = y.top*x.bottom
def Cost.atMost (x y : Cost) := x.top*y.bottom ≤ y.top*x.bottom
def bits (b : Nat) : Cost := ⟨2^b, 1⟩
def info (weight total : Nat) : Cost := ⟨total, weight⟩

theorem chain (s total x conditionalTotal : Nat) :
    (info s total).plus (info x conditionalTotal) =
    info (s*x) (total*conditionalTotal) := rfl

theorem wholeBits (w t b : Nat) :
    (info w t).atMost (bits b) ↔ t ≤ 2^b*w := by
  simp [Cost.atMost, info, bits]

-- Least integral length. This operation requires a supported outcome.
def lengthBits (w t : Nat) : Nat :=
  if t ≤ w then 0 else ((t-1)/w).log2 + 1

theorem length_spec (w t b : Nat) (hw : 0 < w) :
    lengthBits w t ≤ b ↔ (info w t).atMost (bits b) := by
  rw [wholeBits]
  unfold lengthBits
  split
  · rename_i h
    have := Nat.mul_le_mul_right w (show 1 ≤ 2^b from Nat.pow_pos (by decide))
    simp only [Nat.one_mul] at this
    omega
  · rename_i h
    have hn : (t-1)/w ≠ 0 := by
      have := (Nat.le_div_iff_mul_le hw).2 (show 1*w ≤ t-1 by omega)
      omega
    change ((t-1)/w).log2 < b ↔ _
    rw [Nat.log2_lt hn, Nat.div_lt_iff_lt_mul hw]
    omega

-- A finite mixture on a common grid. Each row carries prior weight
-- and the conditional weight assigned to one fixed event.
def mass : List (Nat × Nat) → Nat
  | [] => 0
  | (s,x)::xs => s*x + mass xs

def mixture (xs : List (Nat × Nat)) (priorTotal grid : Nat) :=
  info (mass xs) (priorTotal*grid)

theorem route_le (xs : List (Nat × Nat)) (s x : Nat) (h : (s,x) ∈ xs) :
    s*x ≤ mass xs := by
  induction xs with
  | nil => simp at h
  | cons a xs ih =>
    rcases a with ⟨u,v⟩
    rcases List.mem_cons.mp h with eq | rest
    · cases eq; exact Nat.le_add_right _ _
    · exact Nat.le_trans (ih rest) (Nat.le_add_left _ _)

theorem overlap (xs : List (Nat × Nat)) (s x t g : Nat) (h : (s,x) ∈ xs) :
    (mixture xs t g).atMost ((info s t).plus (info x g)) :=
  Nat.mul_le_mul_left (t*g) (route_le xs s x h)

-- Integer AM-GM. Replace a pair straddling m with m and its complement.
private def sumN : List Nat → Nat
  | [] => 0
  | x::xs => x + sumN xs
private def prodN : List Nat → Nat
  | [] => 1
  | x::xs => x * prodN xs

private theorem extract (P : Nat → Prop) (xs : List Nat)
    (h : ∃ y ∈ xs, P y) :
    ∃ y ys, P y ∧ sumN xs = y + sumN ys ∧ prodN xs = y * prodN ys ∧
      xs.length = ys.length+1 := by
  induction xs with
  | nil => simp at h
  | cons x xs ih =>
    obtain ⟨y, mem, hy⟩ := h
    rcases List.mem_cons.mp mem with e | m
    · subst y; exact ⟨x,xs,hy,rfl,rfl,rfl⟩
    · obtain ⟨z,zs,hz,s,p,l⟩ := ih ⟨y,m,hy⟩
      exact ⟨z,x::zs,hz, by simp only [sumN,s]; omega,
        by simp only [prodN,p]; ac_rfl, by simp [l]⟩

private theorem pairBound (x y m : Nat) (a : x ≤ m) (b : m ≤ y) :
    x*y ≤ m*(x+y-m) := by
  have h := Nat.mul_le_mul_right (y-m) a
  rw [Nat.mul_sub, Nat.mul_sub, Nat.mul_comm x m] at h
  have h₁ := Nat.mul_le_mul_left x b
  rw [Nat.mul_comm x m] at h₁
  have h₂ := Nat.mul_le_mul_left m b
  rw [Nat.mul_sub, Nat.mul_add]
  omega

private theorem amgm (m : Nat) (xs : List Nat)
    (h : sumN xs = m*xs.length) : prodN xs ≤ m^xs.length := by
  match xs with
  | [] => simp [prodN]
  | x::tail =>
    simp only [sumN,List.length_cons,Nat.mul_succ] at h
    simp only [prodN,List.length_cons,Nat.pow_succ]
    by_cases eq : x = m
    · subst x
      rw [Nat.mul_comm]
      exact Nat.mul_le_mul_right _ (amgm m tail (by omega))
    have opposite : ∃ y ∈ tail, (x ≤ m ∧ m ≤ y) ∨ (y ≤ m ∧ m ≤ x) := by
      apply Classical.byContradiction
      intro no
      by_cases a : x ≤ m
      · have upper : ∀ l : List Nat, (∀ z ∈ l, z ≤ m) → sumN l ≤ m*l.length := by
          intro l
          induction l with
          | nil => simp [sumN]
          | cons z zs ih =>
            intro hz
            have := ih (fun u hu => hz u (List.mem_cons_of_mem _ hu))
            have := hz z (by simp)
            simp only [sumN,List.length_cons,Nat.mul_succ]; omega
        have := upper tail (fun z hz => Nat.le_of_not_ge fun ge => no ⟨z,hz,.inl ⟨a,ge⟩⟩)
        omega
      · have lower : ∀ l : List Nat, (∀ z ∈ l, m ≤ z) → m*l.length ≤ sumN l := by
          intro l
          induction l with
          | nil => simp [sumN]
          | cons z zs ih =>
            intro hz
            have := ih (fun u hu => hz u (List.mem_cons_of_mem _ hu))
            have := hz z (by simp)
            simp only [sumN,List.length_cons,Nat.mul_succ]; omega
        have := lower tail (fun z hz => Nat.le_of_not_ge fun le => no ⟨z,hz,.inr ⟨le,by omega⟩⟩)
        omega
    obtain ⟨y,ys,side,s,p,l⟩ := extract _ tail opposite
    have pair : x*y ≤ m*(x+y-m) := by
      rcases side with ab | ba
      · exact pairBound x y m ab.1 ab.2
      · rw [Nat.mul_comm x y, Nat.add_comm x y]; exact pairBound y x m ba.1 ba.2
    have recBound := amgm m ((x+y-m)::ys) (by
      simp only [sumN,List.length_cons,← l]; omega)
    simp only [prodN,List.length_cons,← l] at recBound
    rw [p, ← Nat.mul_assoc, Nat.mul_comm (m^tail.length)]
    exact Nat.le_trans (Nat.mul_le_mul_right _ pair)
      (by rw [Nat.mul_assoc]; exact Nat.mul_le_mul_left _ recBound)
termination_by xs.length
decreasing_by all_goals simp_all only [List.length_cons]; all_goals omega


private theorem amgm_le (m : Nat) (xs : List Nat)
    (h : sumN xs ≤ m*xs.length) : prodN xs ≤ m^xs.length := by
  cases xs with
  | nil => simp [prodN]
  | cons x xs =>
    simp only [sumN] at h
    have b := amgm m ((m*(x::xs).length-sumN xs)::xs) (by
      rw [sumN]; simp only [List.length_cons] at *; omega)
    exact Nat.le_trans (Nat.mul_le_mul_right (prodN xs)
      (show x ≤ m*(x::xs).length-sumN xs by omega)) b

-- Rows are (observed count, model weight). The model denominator may
-- exceed the sum of weights, as for incomplete prefix codes.
abbrev Table := List (Nat × Nat)
def count : Table → Nat
  | [] => 0
  | (n,_)::xs => n + count xs
def weight : Table → Nat
  | [] => 0
  | (_,q)::xs => q + weight xs
def empirical : Table → Nat
  | [] => 1
  | (n,_)::xs => n^n * empirical xs
def predicted : Table → Nat
  | [] => 1
  | (n,q)::xs => q^n * predicted xs

-- Each cost represents the entire block, i.e. N times the per-event value.
def entropy (xs : Table) : Cost := ⟨count xs ^ count xs, empirical xs⟩
def crossEntropy (xs : Table) (d : Nat) : Cost := ⟨d ^ count xs, predicted xs⟩
def divergence (xs : Table) (d : Nat) : Cost :=
  ⟨d ^ count xs * empirical xs, count xs ^ count xs * predicted xs⟩

theorem decomposition (xs : Table) (d : Nat) :
    (crossEntropy xs d).same ((entropy xs).plus (divergence xs d)) := by
  unfold Cost.same Cost.plus entropy crossEntropy divergence
  dsimp
  ac_rfl

private theorem replicateFacts (k v : Nat) :
    sumN (List.replicate k v) = k*v ∧ prodN (List.replicate k v) = v^k := by
  induction k with
  | zero => simp [sumN, prodN]
  | succ n ih =>
    simp only [List.replicate_succ,sumN,prodN,ih.1,ih.2,Nat.succ_mul,Nat.pow_succ]
    exact ⟨Nat.add_comm _ _, Nat.mul_comm _ _⟩

private theorem appendFacts (xs ys : List Nat) :
    sumN (xs++ys) = sumN xs + sumN ys ∧ prodN (xs++ys) = prodN xs * prodN ys := by
  induction xs with
  | nil => simp [sumN,prodN]
  | cons x xs ih => simp [sumN,prodN,ih.1,ih.2,Nat.add_assoc,Nat.mul_assoc]

-- Clear empirical denominators. The list of ratios is only a proof
-- witness. The optimizer need not expand counts into individual events.
private def ratios (k : Nat) : Table → List Nat
  | [] => []
  | (n,q)::xs => List.replicate n (k*q/n) ++ ratios k xs

private def scale : Table → Nat
  | [] => 1
  | (n,_)::xs => max 1 n * scale xs

private theorem positive (xs : Table) : 0 < scale xs := by
  induction xs with
  | nil => decide
  | cons a xs ih =>
    cases a
    exact Nat.mul_pos (by omega : 0 < max 1 _) ih

private theorem facts (xs : Table) (k : Nat) (hk : scale xs ∣ k) :
    (ratios k xs).length = count xs ∧
    sumN (ratios k xs) ≤ k * weight xs ∧
    prodN (ratios k xs) * empirical xs = k ^ count xs * predicted xs := by
  induction xs with
  | nil => simp [ratios,count,weight,sumN,prodN,empirical,predicted]
  | cons a xs ih =>
    rcases a with ⟨n,q⟩
    rw [scale] at hk
    obtain ⟨len, bound, eq⟩ := ih (Nat.dvd_trans (Nat.dvd_mul_left _ _) hk)
    have factor : (k*q/n)^n * n^n = k^n * q^n := by
      by_cases hn : n = 0
      · simp [hn]
      have dvd : n ∣ k := Nat.dvd_trans (by
        rw [Nat.max_eq_right (show 1 ≤ n by omega)]; exact Nat.dvd_mul_right _ _) hk
      rw [← Nat.mul_pow, Nat.div_mul_cancel (Nat.dvd_mul_right_of_dvd dvd q), Nat.mul_pow]
    refine ⟨by simp [ratios,count,len], ?_, ?_⟩
    · rw [ratios,(appendFacts _ _).1,(replicateFacts _ _).1,weight,Nat.mul_add]
      exact Nat.add_le_add (Nat.mul_div_le _ _) bound
    · rw [ratios,(appendFacts _ _).2,(replicateFacts _ _).2,empirical,count,predicted,Nat.pow_add]
      calc
        _ = ((k*q/n)^n * n^n) * (prodN (ratios k xs) * empirical xs) := by ac_rfl
        _ = _ := by rw [factor,eq]; ac_rfl

theorem gibbs (xs : Table) (d : Nat) (_hd : 0 < d) (valid : weight xs ≤ d) :
    (entropy xs).atMost (crossEntropy xs d) := by
  let n := count xs
  let s := scale xs
  obtain ⟨len, bound, eq⟩ := facts xs (s*n) (Nat.dvd_mul_right _ _)
  have h : sumN (ratios (s*n) xs) ≤ (s*d)*(ratios (s*n) xs).length := by
    rw [len]
    exact Nat.le_trans bound (Nat.le_trans (Nat.mul_le_mul_left _ valid)
      (by unfold n; exact Nat.le_of_eq (by ac_rfl)))
  have b := Nat.mul_le_mul_right (empirical xs) (amgm_le _ _ h)
  rw [eq,len,Nat.mul_pow,Nat.mul_pow,Nat.mul_assoc,Nat.mul_assoc] at b
  exact Nat.le_of_mul_le_mul_left b (Nat.pow_pos (positive xs))

theorem nonnegative (xs : Table) (d : Nat) (_hd : 0 < d) (valid : weight xs ≤ d) :
    (bits 0).atMost (divergence xs d) := by
  simpa [bits,Cost.atMost,divergence] using
    (show count xs ^ count xs * predicted xs ≤ d ^ count xs * empirical xs
      from gibbs xs d _hd valid)


-- A normalized hierarchical model with one common conditional grid.
theorem mixture_mass (xs : Table) (grid : Nat)
    (valid : ∀ a ∈ xs, a.2 ≤ grid) : mass xs ≤ count xs * grid := by
  induction xs with
  | nil => simp [mass,count]
  | cons a xs ih =>
    rcases a with ⟨s,x⟩
    rw [mass,count,Nat.add_mul]
    exact Nat.add_le_add (Nat.mul_le_mul_left _ (valid (s,x) (by simp)))
      (ih (fun a ha => valid a (List.mem_cons_of_mem _ ha)))

-- The Shannon length lies within one bit of the exact information.
theorem rounded (w t : Nat) (hw : 0 < w) (ht : w ≤ t) :
    t ≤ 2^(lengthBits w t)*w ∧ 2^(lengthBits w t)*w < 2*t := by
  constructor
  · exact (wholeBits _ _ _).mp ((length_spec _ _ _ hw).mp (Nat.le_refl _))
  · cases e : lengthBits w t with
    | zero => simp; omega
    | succ k =>
      have h : ¬ t ≤ 2^k*w := fun a => by
        have := (length_spec w t k hw).mpr ((wholeBits _ _ _).mpr a)
        omega
      rw [Nat.pow_succ, Nat.mul_comm (2^k), Nat.mul_assoc]
      omega

-- Scaled Kraft sum for the rounded lengths of positive event counts.
-- Choose a common power of two grid at least as deep as every length
-- so each division below is exact.
def slots (t grid : Nat) : List Nat → Nat
  | [] => 0
  | w::ws => grid / 2^lengthBits w t + slots t grid ws

theorem kraft (ws : List Nat) (t grid : Nat) (ht : 0 < t)
    (total : ws.sum = t) (support : ∀ w ∈ ws, 0 < w) :
    slots t grid ws ≤ grid := by
  have aux : ∀ l : List Nat, (∀ w ∈ l, 0 < w) →
      slots t grid l * t ≤ grid*l.sum := by
    intro l
    induction l with
    | nil => simp [slots]
    | cons w l ih =>
      intro pos
      have hw := pos w (by simp)
      have cover := (wholeBits _ _ _).mp ((length_spec w t _ hw).mp (Nat.le_refl _))
      rw [slots,Nat.add_mul,List.sum_cons,Nat.mul_add]
      refine Nat.add_le_add ?_ (ih (fun x hx => pos x (List.mem_cons_of_mem _ hx)))
      apply Nat.le_trans (Nat.mul_le_mul_left _ cover)
      rw [← Nat.mul_assoc,Nat.mul_comm (_ / _)]
      exact Nat.mul_le_mul_right _ (Nat.mul_div_le _ _)
  have h := aux ws support
  rw [total] at h
  exact Nat.le_of_mul_le_mul_right h ht

-- Exact comparison at one model denominator. The supplied extra bits
-- include reader, model, framing and selection changes.
theorem pays (old new : Table) (d extra : Nat) (hd : 0 < d)
    (sameCount : count old = count new) :
    ((crossEntropy new d).plus (bits extra)).atMost (crossEntropy old d) ↔
      2^extra * predicted old ≤ predicted new := by
  simp only [Cost.atMost, Cost.plus, crossEntropy, bits, sameCount,
    Nat.mul_one,Nat.mul_assoc]
  exact ⟨fun h => Nat.le_of_mul_le_mul_left h (Nat.pow_pos hd), Nat.mul_le_mul_left _⟩

end Shannon

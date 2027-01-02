import Std

/- Lean 4.19. Standalone companion to MinArc.CorpusOrder.
All charges use the same integer unit. Include metadata in step or finish.
The recursion specifies a subset DP. This reference evaluator does not cache. -/
namespace MinArc.ProbabilityOrder

-- Scalar probability coordinates in ticks with a common denominator.
def travel (p : Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => (x-p) + (p-x) + travel x xs

theorem reaches (p x : Nat) (xs : List Nat) (hx : x ∈ xs) :
    x ≤ p + travel p xs := by
  induction xs generalizing p with
  | nil => simp at hx
  | cons y ys ih =>
    rw [travel]
    rcases List.mem_cons.mp hx with h | h
    · omega
    · have := ih y h
      omega

theorem endpoint (p : Nat) (xs : List Nat) (h : (p :: xs).Pairwise (· ≤ ·)) :
    ∃ x ∈ p :: xs, p + travel p xs = x := by
  induction xs generalizing p with
  | nil => exact ⟨p, by simp, by simp [travel]⟩
  | cons y ys ih =>
    obtain ⟨le, tail⟩ := List.pairwise_cons.mp h
    have := le y (by simp)
    obtain ⟨x, mem, eq⟩ := ih y tail
    exact ⟨x, List.mem_cons_of_mem _ mem, by rw [travel]; omega⟩

-- Starting at probability zero and with no return charge, sorting is exact.
theorem sortedOptimal (xs ys : List Nat) (h : xs.Pairwise (· ≤ ·))
    (perm : xs.Perm ys) : travel 0 xs ≤ travel 0 ys := by
  obtain ⟨x, mem, eq⟩ := endpoint 0 xs (List.pairwise_cons.mpr ⟨by simp, h⟩)
  rcases List.mem_cons.mp mem with e | e
  · omega
  · have := reaches 0 x ys (perm.mem_iff.mp e)
    omega

-- Conditional dyadic factors 1/2^k. Compare their products by denominators.
def denom : List Nat → Nat
  | [] => 1
  | k :: ks => 2^k * denom ks
theorem dyadic (ks : List Nat) : denom ks = 2^ks.sum := by
  induction ks with
  | nil => rfl
  | cons k ks ih => simp only [denom, List.sum_cons, ih, Nat.pow_add]

-- A state may hold the full decoder history or just the preceding document.
structure Model (S : Type) where
  step : S → Nat → Bool → Nat × S -- true requests a reset
  finish : S → Nat

variable {S : Type} (m : Model S)
abbrev Route := List (Nat × Bool)
def price (s : S) : Route → Nat
  | [] => m.finish s
  | (x,b) :: r => (m.step s x b).1 + price (m.step s x b).2 r

-- Retain the actual plan as a witness.
def pick (f : Nat → Nat × Route) (x : Nat) : List Nat → Nat × Route
  | [] => f x
  | y :: ys =>
    let a := f x
    let b := pick f y ys
    if a.1 ≤ b.1 then a else b

theorem pickSpec (f : Nat → Nat × Route) (x : Nat) (xs : List Nat) :
    (∃ i ∈ x :: xs, pick f x xs = f i) ∧
    ∀ i ∈ x :: xs, (pick f x xs).1 ≤ (f i).1 := by
  induction xs generalizing x with
  | nil => simp [pick]
  | cons y ys ih =>
    obtain ⟨⟨j,hj,ej⟩,lo⟩ := ih y
    simp only [pick]
    split
    · refine ⟨⟨x, by simp, rfl⟩, ?_⟩
      intro i hi
      rcases List.mem_cons.mp hi with rfl | hi
      · exact Nat.le_refl _
      · exact Nat.le_trans (by assumption) (lo i hi)
    · refine ⟨⟨j,List.mem_cons_of_mem _ hj,ej⟩, ?_⟩
      intro i hi
      rcases List.mem_cons.mp hi with rfl | hi
      · omega
      · exact lo i hi

def branch (s : S) (xs : List Nat) (recall : S → List Nat → Nat × Route)
    (x : Nat) (b : Bool) : Nat × Route :=
  let t := m.step s x b
  let r := recall t.2 (xs.erase x)
  (t.1 + r.1, (x,b) :: r.2)

def cheaper (f : Bool → Nat × Route) :=
  if (f false).1 ≤ (f true).1 then f false else f true

def solve : Nat → S → List Nat → Nat × Route
  | 0, s, _ => (m.finish s, [])
  | _+1, s, [] => (m.finish s, [])
  | n+1, s, x::xs =>
    pick (fun i => cheaper (branch m s (x::xs) (solve n) i)) x xs

def Valid (s : S) (xs : List Nat) (a : Nat × Route) :=
  xs.Perm (a.2.map Prod.fst) ∧ a.1 = price m s a.2

theorem attained (n : Nat) (s : S) (xs : List Nat) (len : xs.length = n) :
    Valid m s xs (solve m n s xs) := by
  induction n generalizing s xs with
  | zero => simp at len; subst xs; simp [Valid,solve,price]
  | succ n ih =>
    cases xs with
    | nil => simp at len
    | cons x xs =>
      rw [solve]
      obtain ⟨i,hi,eq⟩ := (pickSpec (fun i => cheaper (branch m s (x::xs) (solve m n) i)) x xs).1
      rw [eq]
      have ok (b : Bool) : Valid m s (x::xs) (branch m s (x::xs) (solve m n) i b) := by
        obtain ⟨p,e⟩ := ih (m.step s i b).2 ((x::xs).erase i)
          (by rw [List.length_erase_of_mem hi, len]; omega)
        exact ⟨(List.perm_cons_erase hi).trans (p.cons i), congrArg ((m.step s i b).1 + ·) e⟩
      unfold cheaper
      split <;> apply ok

theorem minimum (n : Nat) (s : S) (xs : List Nat) (len : xs.length = n)
    (r : Route) (p : xs.Perm (r.map Prod.fst)) :
    (solve m n s xs).1 ≤ price m s r := by
  induction n generalizing s xs r with
  | zero =>
    simp at len
    subst xs
    simp at p
    subst r
    exact Nat.le_refl _
  | succ n ih =>
    cases xs with
    | nil => simp at len
    | cons x xs =>
      cases r with
      | nil => simp at p
      | cons a r =>
        obtain ⟨i,b⟩ := a
        have hi : i ∈ x::xs := p.mem_iff.mpr (by simp)
        have tail := ih (m.step s i b).2 ((x::xs).erase i)
          (by rw [List.length_erase_of_mem hi,len]; omega) r
          ((List.perm_cons_erase hi).symm.trans p).cons_inv
        rw [solve,price]
        apply Nat.le_trans ((pickSpec (fun j => cheaper (branch m s (x::xs) (solve m n) j)) x xs).2 i hi)
        apply Nat.le_trans _ (Nat.add_le_add_left tail _)
        change (cheaper _).1 ≤ (branch m s (x::xs) (solve m n) i b).1
        unfold cheaper
        cases b <;> split <;> omega

-- A fingerprint is sufficient if equal fingerprints give equal charges,
-- equal terminal costs, and equal successor fingerprints for every action.
theorem sufficient {K : Type} (key : S → K)
    (endEq : ∀ s t, key s = key t → m.finish s = m.finish t)
    (stepEq : ∀ s t, key s = key t → ∀ x b,
      (m.step s x b).1 = (m.step t x b).1 ∧
      key (m.step s x b).2 = key (m.step t x b).2)
    (r : Route) (s t : S) (h : key s = key t) :
    price m s r = price m t r := by
  induction r generalizing s t with
  | nil => exact endEq s t h
  | cons a r ih =>
    obtain ⟨x,b⟩ := a
    obtain ⟨e,k⟩ := stepEq s t h x b
    rw [price,price,e,ih _ _ k]

-- Uniform two-sided route error gives a regret bound for the chosen plan.
-- "actual" may be a complete standalone archive measurement.
theorem regret (s : S) (xs : List Nat) (actual : Route → Nat) (ε : Nat)
    (err : ∀ r : Route, xs.Perm (r.map Prod.fst) →
      actual r ≤ price m s r + ε ∧ price m s r ≤ actual r + ε)
    (r : Route) (p : xs.Perm (r.map Prod.fst)) :
    actual (solve m xs.length s xs).2 ≤ actual r + 2*ε := by
  obtain ⟨perm, eq⟩ := attained m xs.length s xs rfl
  have a := (err _ perm).1
  have b := (err r p).2
  have c := minimum m xs.length s xs rfl r p
  omega

-- A local error budget propagates through two different state machines.
theorem accumulated {T : Type} (other : Model T) (rel : S → T → Prop) (δ f : Nat)
    (terminal : ∀ s t, rel s t → m.finish s ≤ other.finish t + f)
    (localStep : ∀ s t, rel s t → ∀ x b,
      (m.step s x b).1 ≤ (other.step t x b).1 + δ ∧
      rel (m.step s x b).2 (other.step t x b).2)
    (r : Route) (s : S) (t : T) (h : rel s t) :
    price m s r ≤ price other t r + r.length * δ + f := by
  induction r generalizing s t with
  | nil => simpa [price] using terminal s t h
  | cons a r ih =>
    obtain ⟨x,b⟩ := a
    obtain ⟨e,k⟩ := localStep s t h x b
    have := ih _ _ k
    rw [price,price,List.length_cons,Nat.succ_mul]
    omega

-- Synthetic directed transitions. Starting with 2 is cheap, 2 teaches 0.
-- Resetting before 1 costs 4 including the flag, versus 12 to continue.
def demo : Model Nat where
  step s x b :=
    (if b then 4 else if (s == 3 && x == 2) || (s == 2 && x == 0) then 1 else 12, x)
  finish _ := 1

theorem examplePlan : solve demo 3 3 [0,1,2] =
    (7, [(2,false),(0,false),(1,true)]) := by decide
theorem exampleMinimum (r : Route) (h : [0,1,2].Perm (r.map Prod.fst)) :
    7 ≤ price demo 3 r := by
  have := minimum demo 3 3 [0,1,2] rfl r h
  rw [examplePlan] at this
  exact this

-- Three equally spaced probability samples, expressed in integer ticks.
def jet (a b c : Int) := (c, c-b, c-2*b+a)
theorem jetExact (a b c x y z : Int) :
    jet a b c = jet x y z ↔ a = x ∧ b = y ∧ c = z := by
  simp only [jet, Prod.mk.injEq]
  omega

-- A binary joint frequency table on a common sample space.
structure Counts where
  both : Nat
  leftOnly : Nat
  rightOnly : Nat
  neither : Nat

def margins (q : Counts) :=
  (q.both + q.leftOnly, q.both + q.rightOnly,
   q.both + q.leftOnly + q.rightOnly + q.neither)

-- The same pair of fair marginals permits every overlap from 0 to n.
theorem fairOverlap (n k : Nat) (h : k ≤ n) :
    ∃ q : Counts, margins q = (n,n,2*n) ∧ q.both = k := by
  refine ⟨⟨k,n-k,n-k,k⟩, ?_, rfl⟩
  simp only [margins, Prod.mk.injEq]
  omega

-- Safe rejection even when two model estimates have different error bars.
theorem discard (best test low high eBest eTest : Nat)
    (a : best ≤ low + eBest) (b : high ≤ test + eTest)
    (sep : low + eBest + eTest ≤ high) : best ≤ test := by omega

end MinArc.ProbabilityOrder

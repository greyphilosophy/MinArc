import Lean

/- Standalone MinArc model. All costs are natural numbers.
   Archive bits include framing, reader, model and payload.
   ready is cumulative elapsed time to a verified candidate on ONE fixed
   search schedule, relative to the first valid baseline. read is decode time.
   A family may contain invalid candidates. Only exact outputs qualify. -/
namespace MinArc.EnumerationBudget
variable {X I : Type}

-- A total decoder over natural codes enumerates precisely its range.
theorem enumeration (d : Nat → X) (x : X) :
    (∃ n, d n = x) ↔ ∃ fuel n, n < fuel ∧ d n = x := by
  constructor
  · rintro ⟨n,h⟩
    exact ⟨n+1,n,by omega,h⟩
  · rintro ⟨_,n,_,h⟩
    exact ⟨n,h⟩

-- Recovering a rank makes the order collision-free.
theorem rank_unique (rank : X → Nat) (d : Nat → X)
    (h : ∀ x, d (rank x) = x) {x y : X} (e : rank x = rank y) : x = y := by
  rw [← h x, e, h]

-- For fixed-width ranks a permutation cannot change width.
theorem fixed_width (reader width : Nat) (rank : X → Nat) (x y : X)
    (cost : Nat → Nat) (h : ∀ i, cost i = width) :
    reader + cost (rank x) = reader + cost (rank y) := by simp [h]

theorem rank_gain (overhead indexBits old : Nat) :
    overhead + indexBits < old ↔ overhead < old - indexBits := by omega

-- Exact feasibility condition for saving k bits from an old w-bit field.
-- n is the number of surviving objects, numbered consecutively from zero.
theorem constraints (n w k : Nat) (hk : k ≤ w) :
    (∀ i, i < n → i < 2^(w-k)) ↔ n * 2^k ≤ 2^w := by
  have eq : 2^w = (2:Nat)^(w-k) * 2^k := by
    rw [← Nat.pow_add, Nat.sub_add_cancel hk]
  rw [eq, Nat.mul_le_mul_right_iff (by exact Nat.pow_pos (by decide))]
  constructor
  · intro f
    exact Nat.le_of_not_gt (fun h => Nat.lt_irrefl _ (f _ h))
  · intro h i hi
    omega

theorem amortization (reader count old newCost : Nat) :
    reader + count * newCost < count * old ↔ reader < count * (old-newCost) := by
  rw [Nat.mul_sub]; omega

theorem recursive (outer selector direct rankBits : Nat) :
    outer + selector + rankBits < direct + rankBits ↔ outer + selector < direct := by
  omega

-- A derived counter can be substituted into a decoder without transmitting it.
-- External observations must be reproducible if they determine distinct outputs.
theorem replay (clock : I → Nat) (decode : I → Nat → X) :
    ∃ d : I → X, ∀ i, d i = decode i (clock i) := ⟨_,fun _ => rfl⟩

theorem ambiguous (decode : I → Nat → X) (i : I) (a b : Nat)
    (h : decode i a ≠ decode i b) :
    ¬ ∃ d : I → X, d i = decode i a ∧ d i = decode i b := by
  rintro ⟨_,ha,hb⟩
  exact h (ha.symm.trans hb)

structure Trial (X : Type) where
  output : X
  bits : Nat
  ready : Nat
  read : Nat
  deriving DecidableEq

variable {x : X} {p q : Trial X} {s d t e : Nat}
def fits (x : X) (s d : Nat) (p : Trial X) :=
  p.output = x ∧ p.ready ≤ s ∧ p.read ≤ d

def best (pool : Trial X → Prop) (x : X) (s d : Nat) (p : Trial X) :=
  pool p ∧ fits x s d p ∧ ∀ r, pool r → fits x s d r → p.bits ≤ r.bits

variable {pool : Trial X → Prop}
theorem monotone (hp : best pool x s d p) (hq : best pool x t e q)
    (hs : s ≤ t) (hd : d ≤ e) : q.bits ≤ p.bits :=
  hq.2.2 p hp.1 ⟨hp.2.1.1,Nat.le_trans hp.2.1.2.1 hs,Nat.le_trans hp.2.1.2.2 hd⟩

-- Strict improvement needs a smaller candidate outside the original limits.
theorem strict_gain (hp : best pool x s d p) (hq : best pool x t e q) :
    q.bits < p.bits ↔ ∃ r, pool r ∧ fits x t e r ∧
      (s < r.ready ∨ d < r.read) ∧ r.bits < p.bits := by
  constructor
  · intro h
    refine ⟨q,hq.1,hq.2.1,?_,h⟩
    by_cases a : s < q.ready
    · exact Or.inl a
    · right
      apply Nat.lt_of_not_ge
      intro b
      exact (Nat.not_le_of_lt h) (hp.2.2 q hq.1 ⟨hq.2.1.1,by omega,by omega⟩)
  · rintro ⟨r,hr,hf,_,hlt⟩
    exact Nat.lt_of_le_of_lt (hq.2.2 r hr hf) hlt

-- A bounded preference in thousandths of a user-defined extra time cap.
def allowance (cap : Nat) (u : Fin 1001) := cap * u.val / 1000
theorem endpoints (cap : Nat) :
    allowance cap 0 = 0 ∧ allowance cap 1000 = cap := by
  constructor
  · simp [allowance]
  · change cap * 1000 / 1000 = cap
    omega
theorem ordered (cap : Nat) (u v : Fin 1001) (h : u.val ≤ v.val) :
    allowance cap u ≤ allowance cap v :=
  by
    unfold allowance
    have := Nat.mul_le_mul_left cap h
    omega

-- A linear price per tick can miss a budget-optimal solution.
-- (time,bits) = (0,100), (1,99), (2,96). Price a/b, b positive.
theorem missed (a b : Nat) (hb : 0 < b) :
    ¬ (99*b+a ≤ 100*b ∧ 99*b+a ≤ 96*b+2*a) := by omega

def demo (r : Trial Unit) :=
  r = ⟨(),100,0,1⟩ ∨ r = ⟨(),99,1,1⟩ ∨ r = ⟨(),96,2,1⟩
theorem middle_best : best demo () 1 1 ⟨(),99,1,1⟩ := by
  refine ⟨Or.inr (Or.inl rfl), ⟨rfl,by decide,by decide⟩, ?_⟩
  intro r hr
  rcases hr with h | h | h <;> subst r <;> simp [fits]

-- The fractional reduction (old - new)/old lies in [0,1] for positive old.
-- Exact numerators avoid rounding.
theorem savings (hp : best pool x s d p) (hq : best pool x t e q)
    (hs : s ≤ t) (hd : d ≤ e) :
    ∃ n, n ≤ p.bits ∧ q.bits + n = p.bits := by
  have := monotone hp hq hs hd
  exact ⟨p.bits - q.bits,by omega,by omega⟩

-- A valid baseline makes the finite minimum constructive. Keep the earlier
-- incumbent on ties. The output equality models verification, not a free oracle.
instance [DecidableEq X] (x : X) (s d : Nat) (r : Trial X) :
    Decidable (fits x s d r) := by unfold fits; infer_instance

def select [DecidableEq X] (x : X) (s d : Nat) (base : Trial X) :
    List (Trial X) → Trial X
  | [] => base
  | r :: rs =>
    let prev := select x s d base rs
    if fits x s d r ∧ r.bits < prev.bits then r else prev

theorem certified [DecidableEq X] (h : fits x s d p) (rs : List (Trial X)) :
    best (fun r => r = p ∨ r ∈ rs) x s d (select x s d p rs) := by
  induction rs with
  | nil =>
    simp only [select, List.not_mem_nil, or_false]
    exact ⟨rfl,h,fun _ eq _ => by rw [eq]; exact Nat.le_refl _⟩
  | cons r rs ih =>
    obtain ⟨mem,ok,least⟩ := ih
    simp only [select, List.mem_cons]
    split
    · rename_i win
      refine ⟨Or.inr (Or.inl rfl),win.1,?_⟩
      intro y hy fy
      by_cases eq : y = r
      · exact Nat.le_of_eq (congrArg Trial.bits eq.symm)
      · exact Nat.le_trans (Nat.le_of_lt win.2) (least y (hy.imp_right (fun h => h.resolve_left eq)) fy)
    · rename_i lose
      refine ⟨mem.imp_right Or.inr,ok,?_⟩
      intro y hy fy
      by_cases eq : y = r
      · subst y
        exact Nat.le_of_not_gt (fun lt => lose ⟨fy,lt⟩)
      · exact least y (hy.imp_right (fun h => h.resolve_left eq)) fy

-- A faster exact replacement of equal or smaller size preserves every
-- budget at which the removed candidate could have won.
theorem dominates (h : fits x s d p) (same : q.output = p.output)
    (enc : q.ready ≤ p.ready) (dec : q.read ≤ p.read) (size : q.bits ≤ p.bits) :
    fits x s d q ∧ q.bits ≤ p.bits :=
  ⟨⟨same.trans h.1,Nat.le_trans enc h.2.1,Nat.le_trans dec h.2.2⟩,size⟩

-- Holding the read cap fixed isolates search-only improvements.
theorem search_only (hp : best pool x s d p) (hq : best pool x t d q)
    (win : q.bits < p.bits) : s < q.ready := by
  apply Nat.lt_of_not_ge
  intro early
  exact Nat.not_le_of_lt win (hp.2.2 q hq.1 ⟨hq.2.1.1,early,hq.2.1.2.2⟩)

theorem read_only (hp : best pool x s d p) (hq : best pool x s e q)
    (win : q.bits < p.bits) : d < q.read := by
  apply Nat.lt_of_not_ge
  intro fast
  exact Nat.not_le_of_lt win (hp.2.2 q hq.1 ⟨hq.2.1.1,hq.2.1.2.1,fast⟩)

def baseline : Trial Nat := ⟨42,100,0,1⟩
def trials : List (Trial Nat) :=
  [⟨7,1,0,0⟩, ⟨42,100,0,0⟩, ⟨42,99,1,1⟩, ⟨42,96,2,1⟩, ⟨42,90,1,2⟩]

example : select 42 0 1 baseline trials = baseline := by decide
example : select 42 1 1 baseline trials = ⟨42,99,1,1⟩ := by decide
example : select 42 2 1 baseline trials = ⟨42,96,2,1⟩ := by decide
example : select 42 1 2 baseline trials = ⟨42,90,1,2⟩ := by decide
end MinArc.EnumerationBudget

-- Audit transitive dependencies of every local theorem, including examples.
open Lean in
run_cmd do
  let env ← getEnv
  for (name, info) in env.constants.map₂.toList do
    if info.isTheorem then
      for dep in ← collectAxioms name do
        unless [``propext, ``Quot.sound, ``Classical.choice].contains dep do
          throwError "unexpected axiom {dep} in {name}"

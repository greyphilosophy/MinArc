import proofs.Joint

/-! Independent rules for checking a solver certificate against Joint.cost.
The search strategy and the order of the alternatives are untrusted. -/
namespace MinArc.Optimize
open MinArc.Joint
abbrev Fees := List (Nat × Nat)  -- amount, ID
def uses (c : Choice) (i : Nat) := c.needs.contains i
def charge (f : Fees) (p : Plan) :=
  (f.map fun (a,i) => if p.any (fun c => uses c i) then a else 0).sum
def pay (f : Fees) (p : Plan) := (p.map Choice.localCost).sum + charge f p
def step (f : Fees) (c : Choice) := c.localCost + charge f [c]
def remaining (f : Fees) (c : Choice) := f.filter (fun e => !uses c e.2)
def Bound (f : Fees) (m : Menu) (k : Nat) :=
  ∀ p, fitsMenu m p → k ≤ pay f p

-- Dynamic programming. Paying an ID now removes it from every later site.
theorem charge_step (f : Fees) (c : Choice) (p : Plan) :
    charge f (c :: p) = charge f [c] + charge (remaining f c) p := by
  induction f with
  | nil => simp [charge, remaining]
  | cons e f ih =>
    rcases e with ⟨a,i⟩
    unfold remaining charge at *
    simp only [List.map_cons, List.sum_cons, List.filter_cons, List.any_cons,
      List.any_nil, Bool.or_false] at *
    cases h : uses c i <;> simp [h] at * <;> omega

theorem pay_step (f : Fees) (c : Choice) (p : Plan) :
    pay f (c :: p) = step f c + pay (remaining f c) p := by
  unfold pay step
  rw [charge_step, List.map_cons, List.sum_cons]
  omega

-- Any suffix bound proved once for this menu and these unpaid IDs is reusable.
theorem branch {f : Fees} {c : Choice} {cs : Plan} {m : Menu} {k b : Nat}
    (child : Bound (remaining f c) m b) (enough : k ≤ step f c + b)
    (others : Bound f (cs :: m) k) : Bound f ((c :: cs) :: m) k := by
  rintro (_ | ⟨a,p⟩) hp
  · contradiction
  change a ∈ c :: cs ∧ fitsMenu m p at hp
  rcases List.mem_cons.mp hp.1 with rfl | later
  · rw [pay_step]
    exact Nat.le_trans enough (Nat.add_le_add_left (child p hp.2) _)
  · exact others _ (show a ∈ cs ∧ fitsMenu m p from ⟨later, hp.2⟩)

theorem done {f : Fees} {m : Menu} {k : Nat} : Bound f ([] :: m) k := by
  intro p h
  cases p <;> simp [fitsMenu] at h

theorem zero {f : Fees} {m : Menu} : Bound f m 0 := fun _ _ => Nat.zero_le _

-- Algebraic reduction at a site. A cheaper or equal choice with a subset
-- of the same setup IDs cannot increase the cost for ANY continuation.
def dominates (a b : Choice) :=
  decide (a.localCost ≤ b.localCost) && a.needs.all (uses b)

theorem dominance (a b : Choice) (h : dominates a b = true) (f : Fees) (p : Plan) :
    pay f (a :: p) ≤ pay f (b :: p) := by
  rw [dominates, Bool.and_eq_true] at h
  obtain ⟨localLe, subset⟩ := h
  have le := of_decide_eq_true localLe
  have sub (i : Nat) (h : uses a i = true) := List.all_eq_true.mp subset i (List.contains_iff.mp h)
  have fees : charge f (a :: p) ≤ charge f (b :: p) := by
    induction f with
    | nil => exact Nat.le_refl _
    | cons e f ih =>
      rcases e with ⟨amt,i⟩
      unfold charge at *
      simp only [List.map_cons, List.sum_cons, List.any_cons] at *
      apply Nat.add_le_add _ ih
      have := sub i
      cases ha : uses a i <;> cases hb : uses b i <;> simp_all <;> split <;> omega
  unfold pay
  simp only [List.map_cons, List.sum_cons]
  omega

theorem reduce {f : Fees} {cs : Plan} {m : Menu} {k : Nat} (kept : Plan)
    (cover : cs.all (fun b => kept.any (fun a => dominates a b)) = true)
    (small : Bound f (kept :: m) k) : Bound f (cs :: m) k := by
  intro p h
  cases p with
  | nil => contradiction
  | cons b tail =>
    change b ∈ cs ∧ fitsMenu m tail at h
    obtain ⟨a,mem,dom⟩ := List.any_eq_true.mp (List.all_eq_true.mp cover b h.1)
    exact Nat.le_trans (small (a :: tail) ⟨mem,h.2⟩) (dominance a b dom _ _)

-- Split each remaining setup price across sites. Clamp every debit to
-- the balance, so even an over-allocated proposal cannot overstate a bound.
def debit (r : List Nat) (e : Nat × Nat) := min e.1 (r.getD e.2 0)
def shares (f : Fees) (r : List Nat) := f.map (fun e => (debit r e,e.2))
def balance (f : Fees) (r : List Nat) := f.map (fun e => (e.1 - debit r e,e.2))

theorem split_fee (f : Fees) (r : List Nat) (c : Choice) (p : Plan) :
    charge (shares f r) [c] + charge (balance f r) p ≤ charge f (c :: p) := by
  induction f with
  | nil => exact Nat.le_refl _
  | cons e f ih =>
    rcases e with ⟨amt,i⟩
    have cap : debit r (amt,i) ≤ amt := Nat.min_le_left _ _
    unfold charge shares balance at *
    simp only [List.map_cons, List.sum_cons, List.any_cons, List.any_nil, Bool.or_false] at *
    cases uses c i <;> cases (p.any fun a => uses a i) <;> simp only [Bool.false_or, Bool.true_or, Bool.or_true, Bool.or_false, Bool.false_eq_true, if_false, if_true] <;> omega

abbrev Prices := List (Nat × List Nat)
def dualOK : Fees → Menu → Prices → Nat → Bool
  | _, [], [], k => k == 0
  | f, cs :: m, (floor,r) :: rs, k =>
    cs.all (fun c => decide (floor ≤ step (shares f r) c)) &&
      dualOK (balance f r) m rs (k - floor)
  | _, _, _, _ => false

theorem dual {f : Fees} {m : Menu} {rs : Prices} {k : Nat}
    (ok : dualOK f m rs k = true) : Bound f m k := by
  induction m generalizing f rs k with
  | nil =>
    cases rs <;> simp [dualOK] at ok
    subst k; exact zero
  | cons cs m ih =>
    cases rs with
    | nil => contradiction
    | cons e rs =>
      rcases e with ⟨floor,r⟩
      rw [dualOK, Bool.and_eq_true] at ok
      intro p h
      cases p with
      | nil => contradiction
      | cons c tail =>
        change c ∈ cs ∧ fitsMenu m tail at h
        have first : floor ≤ step (shares f r) c :=
          of_decide_eq_true (List.all_eq_true.mp ok.1 c h.1)
        have more := ih ok.2 tail h.2
        have fee := split_fee f r c tail
        unfold step at first
        unfold pay at more ⊢
        rw [List.map_cons, List.sum_cons]
        omega

def Optimal (fees : List Nat) (m : Menu) (p : Plan) :=
  allowed fees m p ∧ ∀ q, allowed fees m q → cost fees p ≤ cost fees q

theorem certify {fees : List Nat} {m : Menu} {p : Plan} {k : Nat}
    (ok : allowed fees m p) (hits : cost fees p = k)
    (lb : Bound fees.zipIdx m k) : Optimal fees m p := by
  refine ⟨ok, fun q h => ?_⟩
  rw [hits]
  exact lb q h.1

-- For a direct/alternative menu, flow on prerequisite edges supplies
-- the split prices. Tightness proves maximum net savings for this closure.
theorem closure {fees : List Nat} {m : Menu} {p : Plan} {rs : Prices}
    (ok : allowed fees m p) (tight : dualOK fees.zipIdx m rs (cost fees p) = true)
    (baseline : Nat) : ∀ q, allowed fees m q →
      (baseline : Int) - cost fees q ≤ (baseline : Int) - cost fees p := by
  intro q h
  have le := (certify ok rfl (dual tight)).2 q h
  omega

theorem prune {f : Fees} {m : Menu} {b spent best : Nat}
    (lb : Bound f m b) (cut : best ≤ spent + b) :
    ∀ p, fitsMenu m p → best ≤ spent + pay f p := by
  intro p hp
  exact Nat.le_trans cut (Nat.add_le_add_left (lb p hp) _)

def checkPlan : Menu → Plan → Bool
  | [], [] => true
  | cs :: m, c :: p => cs.contains c && checkPlan m p
  | _, _ => false

theorem checked {fees : List Nat} {m : Menu} {p : Plan}
    (h : (checkPlan m p && valid fees p) = true) : allowed fees m p := by
  have good (ms : Menu) (ps : Plan) : checkPlan ms ps = true ↔ fitsMenu ms ps := by
    induction ms generalizing ps with
    | nil => cases ps <;> simp [checkPlan, fitsMenu]
    | cons cs ms ih => cases ps <;> simp [checkPlan, fitsMenu, ih]
  rw [Bool.and_eq_true, good] at h
  exact h

#print axioms certify
#print axioms branch
#print axioms dual
#print axioms reduce
#print axioms closure
#print axioms prune
end MinArc.Optimize

namespace MinArc.V1

-- A trace records instruction boundaries, so operand bytes cannot be deleted.
inductive Rewrite : Bytes → Bytes → Prop where
  | stop (p) : Rewrite p p
  | next (fs : List Frame) (p q : Bytes)
      (tail : Rewrite (context fs (simplify p)) q) : Rewrite (context fs p) q

theorem rewrite_sound {p q : Bytes} (h : Rewrite p q) :
    Equiv p q ∧ q.length ≤ p.length := by
  induction h with
  | stop => exact ⟨rfl, Nat.le_refl _⟩
  | next fs p q _ ih =>
    have s := simplify_spec p
    refine ⟨Eq.trans (replace_inside s.1 fs) ih.1, Nat.le_trans ih.2 ?_⟩
    by_cases e : simplify p = p
    · simp only [e, Nat.le_refl]
    · have lt : (simplify p).length < p.length := by
        unfold simplify at e ⊢
        split <;> simp_all <;> omega
      exact Nat.le_of_lt (smaller_inside lt fs)

#print axioms rewrite_sound
end MinArc.V1

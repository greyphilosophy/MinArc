import proofs.TargetRank
import proofs.TransformBytes

/-! Target-first model selection. Units are bytes, with all one-time
costs charged once. A floor always includes unavoidable framing. -/
namespace MinArc.Targets
open TargetRank TransformBytes

-- 1. Eliminate a descriptor even before touching its payload.
theorem descriptionExclusion (model token index incumbent : Nat)
    (expensive : incumbent ≤ model + token) :
    ¬ model + token + index < incumbent := by omega

-- 2. For a fixed-length rank the cardinality test is exact, including
-- a singleton at zero bytes. Empty sets cannot provide a valid rank.
theorem cardinalityExclusion (size paid budget : Nat) :
    paid + width size < budget ↔
      paid < budget ∧ size ≤ 2^(8*(budget-paid-1)) := by
  rw [← byteFits]
  omega

-- 3. Failure of a necessary projection is sufficient to exclude membership.
theorem membershipExclusion (target projected : Bytes → Prop) (n : Nat)
    (necessary : ∀ y, target y → projected (y.take n)) (x : Bytes) (p : List Op)
    (miss : ¬ projected (run p (x.take n))) : ¬ target (run p x) := by
  intro member
  exact miss (by rw [runTake]; exact necessary _ member)

-- 4. A finer weight vector must save more rank bytes than its extra fields.
theorem refinementDominance (base extra oldRank floor newRank : Nat)
    (bound : floor ≤ newRank) (dom : oldRank ≤ extra + floor) :
    base + oldRank ≤ base + extra + newRank := by omega

-- 5. A two-op definition costs two bytes once. Substitution saves one
-- byte exactly on pages with a member of the tied lowest inline class.
structure Page where
  inlineCost : Nat
  offers : List Nat

def can (p : Page) (id : Nat) := p.offers.contains id
def uses (ps : List Page) (id : Nat) := (ps.filter fun p => can p id).length
def full (ps : List Page) := (ps.map Page.inlineCost).sum
def changed (ps : List Page) (id : Nat) :=
  (ps.map fun p => if can p id then p.inlineCost-1 else p.inlineCost).sum

theorem localSaving (old pair : Nat) (positive : 0 < pair) (least : old ≤ pair) :
    min old (pair-1) = if pair = old then old-1 else old := by
  split <;> omega

theorem oneCredit (ps : List Page) (id : Nat)
    (positive : ∀ p ∈ ps, 0 < p.inlineCost) :
    changed ps id + uses ps id = full ps := by
  induction ps with
  | nil => simp [changed, uses, full]
  | cons p ps ih =>
    have hp := positive p (by simp)
    have eq := ih (fun t m => positive t (List.mem_cons_of_mem _ m))
    unfold changed uses full at *
    cases h : can p id <;> simp [h] <;> omega

theorem amortize (ps : List Page) (id : Nat)
    (positive : ∀ p ∈ ps, 0 < p.inlineCost) :
    2 + changed ps id < full ps ↔ 2 < uses ps id := by
  have := oneCredit ps id positive
  omega

theorem bestPrimitive (ps : List Page) (a b : Nat)
    (positive : ∀ p ∈ ps, 0 < p.inlineCost) (votes : uses ps b ≤ uses ps a) :
    min (full ps) (2 + changed ps a) ≤ min (full ps) (2 + changed ps b) := by
  have := oneCredit ps a positive
  have := oneCredit ps b positive
  omega

-- 6. Enumerate the supplied model families from lowest target byte price.
structure Job where
  model : Nat
  indexFloor : Nat
  routeFloor : Nat
  actual : Nat

def Job.target (j : Job) := j.model + j.indexFloor
def Job.bound (j : Job) := j.target + j.routeFloor
def ordered (key : Job → Nat) (jobs : List Job) :=
  jobs.mergeSort fun a b => decide (key a ≤ key b)

theorem generate (key : Job → Nat) (jobs : List Job) :
    (ordered key jobs).Perm jobs ∧
    (ordered key jobs).Pairwise (fun a b => key a ≤ key b) := by
  refine ⟨List.mergeSort_perm _ _, ?_⟩
  let cmp := fun (a b : Job) => decide (key a ≤ key b)
  have trans : ∀ a b c, cmp a b = true → cmp b c = true → cmp a c = true := by
    simp [cmp]; intros; omega
  have total : ∀ a b, (cmp a b || cmp b a) = true := by
    intro a b
    simp [cmp]
    omega
  exact (List.sorted_mergeSort trans total jobs).imp (fun h => of_decide_eq_true h)

-- 7. Evaluate the image symbolically by testing its index. No enumeration
-- of all ranks is needed. This also connects the index to the decoded page.
structure Family where
  size : Nat
  rank : Bytes → Nat
  decode : Nat → Bytes
  member : Bytes → Prop
  fits : ∀ y, member y → rank y < size
  inverse : ∀ y, member y → decode (rank y) = y
  valid : ∀ i, i < size → member (decode i)

theorem symbolic (f : Family) (x : Bytes) (p : List Op) :
    f.member (run p x) ↔ ∃ i, i < f.size ∧ restore p (f.decode i) = x := by
  constructor
  · intro h
    exact ⟨_, f.fits _ h, by rw [f.inverse _ h,restoreRun]⟩
  · rintro ⟨i,hi,rfl⟩
    rw [runRestore]
    exact f.valid _ hi

-- 8. Invert the target prefixes once, then join to a forward midpoint.
def meets (x : Bytes) (n : Nat) (p q : List Op) (ends : List Bytes) :=
  run p (x.take n) ∈ ends.map (restore q)

theorem meetIff (x : Bytes) (n : Nat) (p q : List Op) (ends : List Bytes) :
    meets x n p q ends ↔ (run (p++q) x).take n ∈ ends := by
  unfold meets
  rw [List.mem_map, ← runTake, runAppend]
  constructor
  · rintro ⟨z,hz,eq⟩
    rw [← eq, runRestore]
    exact hz
  · intro h
    exact ⟨_,h,restoreRun _ _⟩

-- 9. The cheapest prefix-compatible route is a lower bound. The join
-- may admit false positives, so the actual payload must still be checked.
structure Route where
  front : List Op
  back : List Op
  fee : Nat

theorem reachFloor (x : Bytes) (n : Nat) (ends : List Bytes)
    (routes : List Route) (family : Bytes → Prop) (lb : Nat)
    (covers : ∀ y, family y → y.take n ∈ ends)
    (minimum : ∀ r ∈ routes, meets x n r.front r.back ends → lb ≤ r.fee)
    (r : Route) (mem : r ∈ routes) (hit : family (run (r.front++r.back) x)) :
    lb ≤ r.fee := minimum r mem ((meetIff ..).mpr (covers _ hit))

-- 10. Best-first stopping. The full remaining suffix is ruled out when
-- the smallest admissible lower bound reaches the incumbent.
theorem bestFirst (jobs : List Job) (j : Job) (rest : List Job) (inc : Nat)
    (sorted : ordered Job.bound jobs = j :: rest)
    (safe : ∀ a ∈ jobs, a.bound ≤ a.actual) (stop : inc ≤ j.bound) :
    ∀ a ∈ jobs, inc ≤ a.actual := by
  obtain ⟨perm,pairs⟩ := generate Job.bound jobs
  rw [sorted] at perm pairs
  intro a mem
  apply Nat.le_trans _ (safe a mem)
  have := perm.mem_iff.mpr mem
  rcases List.mem_cons.mp this with rfl | h
  · exact stop
  · exact Nat.le_trans stop ((List.pairwise_cons.mp pairs).1 _ h)

end MinArc.Targets

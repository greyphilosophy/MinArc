import proofs.TargetRank

/-! Sets are predicates on a target. The certificate accounts for model,
index and framing in the same units. Edges are entire segment records. -/
namespace MinArc.SetCertificates
variable {α : Type} {A B C : α → Prop} {x : α}

theorem inclusion (sub : ∀ y, A y → B y) (miss : ¬ B x) : ¬ A x :=
  fun h => miss (sub x h)

theorem exclusion (apart : ∀ y, A y → B y → False)
    (child : ∀ y, C y → B y) (hit : A x) : ¬ C x :=
  fun h => apart x hit (child x h)

def inter (P Q : α → Prop) := fun y => P y ∧ Q y
def diff (P Q : α → Prop) := fun y => P y ∧ ¬ Q y

theorem intersection (a : A x) (b : B x) : inter A B x := ⟨a,b⟩
theorem difference (a : A x) (b : ¬ B x) : diff A B x := ⟨a,b⟩

theorem dominance (a b i j : Nat) (model : a ≤ b) (index : i ≤ j) :
    a+i ≤ b+j := Nat.add_le_add model index

theorem alphabetDominance (fee small large : Nat) (h : small ≤ large) :
    fee + TargetRank.width small ≤ fee + TargetRank.width large := by
  apply dominance _ _ _ _ (Nat.le_refl _)
  apply (TargetRank.byteFits ..).mpr
  exact Nat.le_trans h ((TargetRank.byteFits ..).mp (Nat.le_refl _))

structure Candidate (α : Type) where
  accepts : α → Prop
  model : Nat
  index : Nat

def price (a : Candidate α) := a.model + a.index

-- Each family is either excluded, bounded, or covered by an already
-- bounded offer with no larger model and no larger index.
inductive Reason (x : α) (bound : Nat) (a : Candidate α) : Prop
  | excluded (miss : ¬ a.accepts x)
  | floor (h : bound ≤ price a)
  | dominated (b : Candidate α) (hit : b.accepts x)
      (paid : bound ≤ price b) (m : b.model ≤ a.model) (i : b.index ≤ a.index)

theorem localCertificate (menu : List (Candidate α)) (winner : Candidate α)
    (mem : winner ∈ menu) (hit : winner.accepts x)
    (closed : ∀ a ∈ menu, Reason x (price winner) a) :
    winner ∈ menu ∧ winner.accepts x ∧
      ∀ a ∈ menu, a.accepts x → price winner ≤ price a := by
  refine ⟨mem,hit,?_⟩
  intro a ma ha
  cases closed a ma with
  | excluded miss => exact False.elim (miss ha)
  | floor h => exact h
  | dominated _ _ paid m i => exact Nat.le_trans paid (dominance _ _ _ _ m i)

structure Edge where
  src : Nat
  dst : Nat
  cost : Nat
  deriving DecidableEq, Repr

inductive Path (menu : List Edge) : Nat → Nat → Prop
  | start : Path menu 0 0
  | step {i c : Nat} (p : Path menu i c) (e : Edge)
      (mem : e ∈ menu) (linked : e.src = i) : Path menu e.dst (c + e.cost)

def checkLower (menu : List Edge) (d : List Nat) : Bool :=
  d[0]? == some 0 && menu.all fun e =>
    decide (e.src < e.dst ∧ e.dst < d.length ∧
      d[e.dst]! ≤ d[e.src]! + e.cost)

theorem lower (menu : List Edge) (d : List Nat) (ok : checkLower menu d = true)
    {j c : Nat} (p : Path menu j c) : d[j]! ≤ c := by
  simp only [checkLower, Bool.and_eq_true, beq_iff_eq, List.all_eq_true,
    decide_eq_true_eq] at ok
  induction p with
  | start =>
    cases d with
    | nil => simp at ok
    | cons a t => simp at ok; simp [ok.1]
  | step prev e mem link ih =>
    have h := (ok.2 e mem).2.2
    rw [link] at h
    exact Nat.le_trans h (Nat.add_le_add_right ih _)

def follow (menu : List Edge) : List Edge → Nat → Nat → Option (Nat × Nat)
  | [], i, c => some (i,c)
  | e::tail, i, c =>
    if e ∈ menu ∧ e.src = i then follow menu tail e.dst (c+e.cost) else none

theorem feasible (menu path : List Edge) {i c j k : Nat}
    (p : Path menu i c) (ok : follow menu path i c = some (j,k)) :
    Path menu j k := by
  induction path generalizing i c with
  | nil => simp [follow] at ok; obtain ⟨rfl,rfl⟩ := ok; exact p
  | cons e tail ih =>
    simp only [follow] at ok
    split at ok
    · rename_i h
      exact ih (.step p e h.1 h.2) ok
    · contradiction

def check (menu path : List Edge) (d : List Nat) (j k : Nat) : Bool :=
  checkLower menu d && d[j]? == some k && follow menu path 0 0 == some (j,k)

theorem optimal (menu path : List Edge) (d : List Nat) (j k : Nat)
    (ok : check menu path d j k = true) :
    Path menu j k ∧ ∀ c, Path menu j c → k ≤ c := by
  simp only [check,Bool.and_eq_true,beq_iff_eq] at ok
  refine ⟨feasible menu path .start ok.2, ?_⟩
  intro c p
  have h := lower menu d ok.1.1 p
  have hk := ok.1.2
  simp [getElem!_def, hk] at h
  exact h

end MinArc.SetCertificates

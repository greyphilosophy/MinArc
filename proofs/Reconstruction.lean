import Std

/-!
A menu is finite and fixes the full cost of each record, including its
descriptor, seed or correction bytes. The order of the records is the
order of reconstruction. No assumption relates a block's file position
to its position in this order. The root is implicit in a parentless record.
-/
namespace MinArc.Reconstruction

variable {n : Nat}

structure Action (n : Nat) where
  target : Fin n
  parents : List (Fin n)
  bytes : Nat
  id : Nat := 0
  deriving DecidableEq, Repr

abbrev Mask (n : Nat) := Fin n → Bool

def empty : Mask n := fun _ => false
def full : Mask n := fun _ => true

def put {α : Type} (x : Fin n → α) (v : Fin n) (b : α) : Fin n → α :=
  fun i => if i = v then b else x i

def advance (s : Mask n) (a : Action n) := put s a.target true

def legal (s : Mask n) (a : Action n) : Bool :=
  !s a.target && a.parents.all s

theorem ready {s : Mask n} {a : Action n} (ok : legal s a = true) :
    ∀ p ∈ a.parents, s p = true := by
  simp only [legal, Bool.and_eq_true, List.all_eq_true] at ok
  exact ok.2

inductive Path (menu : List (Action n)) :
    Mask n → List (Action n) → Mask n → Prop where
  | done (s) : Path menu s [] s
  | step {s t a tail} : a ∈ menu → legal s a = true →
      Path menu (advance s a) tail t → Path menu s (a :: tail) t

def cost (plan : List (Action n)) := (plan.map Action.bytes).sum

variable {menu plan : List (Action n)} {s t : Mask n}

-- A lower bound on the cost to reach each set of available blocks.
def Bellman (menu : List (Action n)) (d : Mask n → Nat) : Prop :=
  ∀ s a, a ∈ menu → legal s a = true → d (advance s a) ≤ d s + a.bytes

theorem lowerBound {d : Mask n → Nat} (cert : Bellman menu d)
    (path : Path menu s plan t) : d t ≤ d s + cost plan := by
  induction path with
  | done => simp [cost]
  | @step s t a tail mem allowed _ ih =>
    have h := cert s a mem allowed
    have e : cost (a :: tail) = a.bytes + cost tail := by simp [cost]
    omega

def Optimal (menu plan : List (Action n)) : Prop :=
  Path menu empty plan full ∧
  ∀ alt, Path menu empty alt full → cost plan ≤ cost alt

theorem certifiedOptimal {d : Mask n → Nat} (cert : Bellman menu d)
    (feasible : Path menu empty plan full)
    (tight : d full = d empty + cost plan) : Optimal menu plan := by
  refine ⟨feasible, fun _ path => ?_⟩
  have h := lowerBound cert path
  omega

-- The local inverse acts on the parents in descriptor order. The action
-- id can index arbitrary record data, including literal or residual bytes.
variable {α : Type}
abbrev Reader (n : Nat) (α : Type) := Action n → List α → α

def replay (read : Reader n α) (x : Fin n → α) : List (Action n) → Fin n → α
  | [] => x
  | a :: tail => replay read (put x a.target (read a (a.parents.map x))) tail

def CorrectOn (s : Mask n) (x source : Fin n → α) : Prop :=
  ∀ i, s i = true → x i = source i

def LocalInverse (menu : List (Action n)) (read : Reader n α) (source : Fin n → α) :=
  ∀ a ∈ menu, read a (a.parents.map source) = source a.target

theorem replayCorrect {read : Reader n α} {source x : Fin n → α}
    (law : LocalInverse menu read source) (path : Path menu s plan t)
    (init : CorrectOn s x source) : CorrectOn t (replay read x plan) source := by
  induction path generalizing x with
  | done => exact init
  | @step s t a tail mem allowed _ ih =>
    have hp : a.parents.map x = a.parents.map source := by
      apply List.map_congr_left
      exact fun i hi => init i (ready allowed i hi)
    rw [replay, hp, law a mem]
    apply ih
    intro i hi
    by_cases h : i = a.target
    · simp [put, h]
    · simp only [put, if_neg h]
      apply init
      simpa [advance, put, h] using hi

theorem exactReconstruction {read : Reader n α} {source : Fin n → α}
    (law : LocalInverse menu read source) (path : Path menu empty plan full)
    (scratch : Fin n → α) : replay read scratch plan = source := by
  have init : CorrectOn empty scratch source := by simp [CorrectOn, empty]
  funext i
  exact replayCorrect law path init i rfl

/-!
Directed cut certificates. A cut is a nonempty subset excluding the
implicit root. Its toll enters the potential when the first member becomes
available. For a single-parent graph these are the directed arborescence
dual inequalities. They remain sound for multi-parent records, although
a matching certificate need not then exist.
-/
structure Cut (n : Nat) where
  first : Fin n
  rest : List (Fin n)
  toll : Nat

def Cut.vertices (c : Cut n) := c.first :: c.rest

def hit (c : Cut n) (s : Mask n) :=
  if c.vertices.any s then c.toll else 0

def charge (c : Cut n) (a : Action n) :=
  if a.target ∈ c.vertices ∧ a.parents.all (fun p => !c.vertices.contains p) = true
  then c.toll else 0

theorem hitStep (c : Cut n) {a : Action n} (ok : legal s a = true) :
    hit c (advance s a) ≤ hit c s + charge c a := by
  unfold hit
  by_cases was : c.vertices.any s = true
  · rw [if_pos was]
    split <;> omega
  rw [if_neg was]
  split
  · next now =>
      have unseen : ∀ i ∈ c.vertices, s i = false := by
        intro i hi
        cases eq : s i with
        | false => rfl
        | true => exact False.elim (was (List.any_eq_true.mpr ⟨i, hi, eq⟩))
      have enters : a.target ∈ c.vertices := by
        obtain ⟨i, hi, seen⟩ := List.any_eq_true.mp now
        by_cases e : i = a.target
        · exact e ▸ hi
        · simp [advance, put, e, unseen i hi] at seen
      have outside : a.parents.all (fun p => !c.vertices.contains p) = true := by
        apply List.all_eq_true.mpr
        intro p hp
        have built := ready ok p hp
        have h : p ∉ c.vertices := fun hin => by rw [unseen p hin] at built; contradiction
        simp [h]
      rw [charge, if_pos ⟨enters, outside⟩, Nat.zero_add]
      exact Nat.le_refl _
  · exact Nat.zero_le _

def potential (cuts : List (Cut n)) (s : Mask n) :=
  (cuts.map fun c => hit c s).sum

def load (cuts : List (Cut n)) (a : Action n) :=
  (cuts.map fun c => charge c a).sum

theorem cutBellman {cuts : List (Cut n)}
    (budget : ∀ a ∈ menu, load cuts a ≤ a.bytes) :
    Bellman menu (potential cuts) := by
  intro s a mem ok
  apply Nat.le_trans _ (Nat.add_le_add_left (budget a mem) (potential cuts s))
  clear budget
  induction cuts with
  | nil => simp [potential, load]
  | cons c rest ih =>
    have h := hitStep c ok
    simp only [potential, load, List.map_cons, List.sum_cons] at ih ⊢
    omega

theorem arborescenceOptimal {cuts : List (Cut n)}
    (budget : ∀ a ∈ menu, load cuts a ≤ a.bytes)
    (feasible : Path menu empty plan full)
    (tight : (cuts.map Cut.toll).sum = cost plan) : Optimal menu plan := by
  apply certifiedOptimal (cutBellman budget) feasible
  have start : potential cuts empty = 0 := by
    clear tight budget
    induction cuts with
    | nil => rfl
    | cons _ _ ih => simp [potential, hit, empty] at ih ⊢; exact ih
  have finish : potential cuts full = (cuts.map Cut.toll).sum := by
    simp [potential, hit, full, Cut.vertices]
  rw [start, finish, tight, Nat.zero_add]

-- Executable checkers allow small certificates to be replayed by the kernel.
def eqMask (s t : Mask n) := (List.finRange n).all fun i => s i == t i

theorem eqMask_iff : eqMask s t = true ↔ s = t := by
  constructor
  · intro h
    funext i
    exact eq_of_beq (List.all_eq_true.mp h i (by simp [List.finRange]))
  · intro h
    simp [h, eqMask]

def valid (menu : List (Action n)) (s : Mask n) : List (Action n) → Bool
  | [] => eqMask s full
  | a :: rest => menu.contains a && legal s a && valid menu (advance s a) rest

theorem validPath (h : valid menu s plan = true) : Path menu s plan full := by
  induction plan generalizing s with
  | nil =>
    have he := eqMask_iff.mp h
    rw [he]
    exact Path.done _
  | cons a rest ih =>
    simp only [valid, Bool.and_eq_true, List.contains_iff_mem] at h
    exact Path.step h.1.1 h.1.2 (ih h.2)

def checkCuts (menu plan : List (Action n)) (cuts : List (Cut n)) :=
  valid menu empty plan &&
  (menu.all fun a => decide (load cuts a ≤ a.bytes)) &&
  ((cuts.map Cut.toll).sum == cost plan)

theorem cutsSound {cuts : List (Cut n)} (h : checkCuts menu plan cuts = true) :
    Optimal menu plan := by
  simp only [checkCuts, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq,
             beq_iff_eq] at h
  exact arborescenceOptimal h.1.2 (validPath h.1.1) h.2

abbrev Table (n : Nat) := List (List (Fin n) × Nat)

def maskOf (vertices : List (Fin n)) : Mask n := fun i => vertices.contains i

-- Each row requires a successor row within the allowed cost
-- for every legal action. This also checks coverage from the empty set.
def covered (table : Table n) (s : Mask n) (budget : Nat) :=
  table.any fun row => eqMask (maskOf row.1) s && decide (row.2 ≤ budget)

theorem coveredRow {table : Table n} {budget : Nat} (h : covered table s budget = true) :
    ∃ row ∈ table, maskOf row.1 = s ∧ row.2 ≤ budget := by
  simpa only [covered, List.any_eq_true, Bool.and_eq_true, eqMask_iff,
              decide_eq_true_eq] using h

def checkRow (menu : List (Action n)) (table : Table n) (price : Nat)
    (row : List (Fin n) × Nat) :=
  let s := maskOf row.1
  (!eqMask s full || decide (price ≤ row.2)) &&
  menu.all fun a => !legal s a || covered table (advance s a) (row.2 + a.bytes)

def checkTable (menu plan : List (Action n)) (table : Table n) :=
  valid menu empty plan && covered table empty 0 &&
  table.all (checkRow menu table (cost plan))

theorem rowBound {table : Table n} {price budget : Nat}
    (rows : table.all (checkRow menu table price) = true)
    (path : Path menu s plan t) (finish : t = full) (start : covered table s budget = true) :
    price ≤ budget + cost plan := by
  induction path generalizing budget with
  | done s =>
    obtain ⟨row, mem, eq, le⟩ := coveredRow start
    have h := List.all_eq_true.mp rows row mem
    simp only [checkRow, eq, finish, eqMask_iff.mpr (Eq.refl (full (n := n))),
               Bool.not_true, Bool.false_or, Bool.and_eq_true, decide_eq_true_eq] at h
    exact Nat.le_trans (Nat.le_trans h.1 le) (Nat.le_add_right _ _)
  | @step s t a tail mem ok _ ih =>
    obtain ⟨row, member, eq, le⟩ := coveredRow start
    have h := List.all_eq_true.mp rows row member
    simp only [checkRow, eq, Bool.and_eq_true] at h
    have step := List.all_eq_true.mp h.2 a mem
    simp only [ok, Bool.not_true, Bool.false_or] at step
    have bound := ih finish step
    have e : cost (a :: tail) = a.bytes + cost tail := by simp [cost]
    omega

theorem tableSound {table : Table n} (h : checkTable menu plan table = true) :
    Optimal menu plan := by
  simp only [checkTable, Bool.and_eq_true] at h
  refine ⟨validPath h.1.1, fun alt path => ?_⟩
  simpa using rowBound h.2 path rfl h.1.2

-- Padded blocks are bit vectors. The predictor can include orientation,
-- truncation, zero padding or a combination of multiple parents. Only
-- the action and its recovered parents are visible to the predictor.
theorem xorReconstruction {w : Nat} (predict : Reader n (BitVec w))
    (source scratch : Fin n → BitVec w) (delta : Action n → BitVec w)
    (encoded : ∀ a ∈ menu,
      delta a = source a.target ^^^ predict a (a.parents.map source))
    (path : Path menu empty plan full) :
    replay (fun a args => delta a ^^^ predict a args) scratch plan = source := by
  apply exactReconstruction _ path
  intro a mem
  simp [encoded a mem, BitVec.xor_assoc]

-- Retaining just the cheapest variant per (target, parents) is exact
-- when every variant recovers the same block and costs are additive.
def Covers (small large : List (Action n)) :=
  ∀ a ∈ large, ∃ b ∈ small,
    b.target = a.target ∧ b.parents = a.parents ∧ b.bytes ≤ a.bytes

theorem replaceVariants {small : List (Action n)} (covers : Covers small menu)
    (path : Path menu s plan t) :
    ∃ other, Path small s other t ∧ cost other ≤ cost plan := by
  induction path with
  | done => exact ⟨[], Path.done _, Nat.le_refl _⟩
  | @step s t a tail mem ok _ ih =>
    obtain ⟨b, hb, target, parents, cheaper⟩ := covers a mem
    obtain ⟨rest, path, le⟩ := ih
    have allowed : legal s b = true := by simpa [legal, target, parents] using ok
    have same : advance s b = advance s a := by simp [advance, target]
    refine ⟨b :: rest, Path.step hb allowed (same.symm ▸ path), ?_⟩
    simpa [cost] using Nat.add_le_add cheaper le

theorem prunedOptimal {small : List (Action n)} (covers : Covers small menu)
    (subset : ∀ a ∈ small, a ∈ menu) (opt : Optimal small plan) :
    Optimal menu plan := by
  constructor
  · suffices lift : ∀ {s t : Mask n} {p}, Path small s p t → Path menu s p t from
      lift opt.1
    intro s t p path
    induction path with
    | done => exact Path.done _
    | step mem ok _ ih => exact Path.step (subset _ mem) ok ih
  · intro alt path
    obtain ⟨rest, hr, le⟩ := replaceVariants covers path
    exact Nat.le_trans (opt.2 rest hr) le


-- Complete byte ledgers. Every page has a fixed three-byte header, and
-- a G candidate pays a one-byte tag once. The old packet size already
-- includes its tag. The outer header and per-chunk frame have fixed width.
structure Chunk where
  incumbent : Nat
  pages : List Nat

def graphSize (c : Chunk) : Nat := 1 + (c.pages.map (fun p => 3 + p)).sum
def choose (c : Chunk) := if graphSize c < c.incumbent then graphSize c else c.incumbent

def archive (size : Chunk → Nat) (cs : List Chunk) :=
  48 + (cs.map (fun c => 40 + size c)).sum

theorem nonRegression (cs : List Chunk) : archive choose cs ≤ archive Chunk.incumbent cs := by
  unfold archive
  apply Nat.add_le_add_left
  induction cs with
  | nil => exact Nat.le_refl _
  | cons c cs ih =>
    simp only [List.map_cons, List.sum_cons]
    apply Nat.add_le_add _ ih
    unfold choose
    split <;> omega

end MinArc.Reconstruction

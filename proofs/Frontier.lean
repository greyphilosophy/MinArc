import Std

/-!
Anytime bounds over a finite menu of lossless descriptions. An unpriced
subtree can stand for many competing terminal programs. The checker takes
the program menu, measured prices and terminal bounds as inputs. The caller
must cover the actual search space and justify any data-dependent floors.
-/
namespace MinArc.Frontier

section Programs
variable {S A : Type} (step : S → A → S) (fee : A → Nat) (payload : S → Nat)

def run (x : S) (p : List A) := p.foldl step x

def bytes : List A → Nat
  | [] => 0
  | op :: p => fee op + bytes p

-- The common one-byte descriptor includes the program length.
def price (x : S) (p : List A) := 1 + bytes fee p + payload (run step x p)

theorem bytesAppend (p s : List A) :
    bytes fee (p ++ s) = bytes fee p + bytes fee s := by
  induction p with
  | nil => simp [bytes]
  | cons a p ih => simp [bytes, ih, Nat.add_assoc]

theorem bytesBound (positive : ∀ op, 1 ≤ fee op) (p : List A) :
    p.length ≤ bytes fee p := by
  induction p with
  | nil => simp
  | cons a p ih =>
    rw [List.length_cons, bytes]
    have := positive a
    omega

-- The terminal lower bound must hold after the suffix. A measured payload
-- for the prefix alone need not survive a further transformation.
theorem programBound (positive : ∀ op, 1 ≤ fee op) (x : S) (p s : List A)
    {extra floor : Nat} (steps : extra ≤ s.length)
    (safe : floor ≤ payload (run step x (p ++ s))) :
    1 + bytes fee p + extra + floor ≤ price step fee payload x (p ++ s) := by
  have := bytesBound fee positive s
  rw [price, bytesAppend]
  omega

-- Internal nodes can stop or extend. The terminal quote covers the first
-- alternative only. A further positive-fee opcode covers the second.
theorem frontierBound (positive : ∀ op, 1 ≤ fee op) (x : S) (p s : List A)
    {quote : Nat} (safe : quote ≤ payload (run step x p)) :
    1 + bytes fee p + min quote 1 ≤ price step fee payload x (p ++ s) := by
  cases s with
  | nil =>
    rw [List.append_nil, price]
    omega
  | cons a tail =>
    have h := programBound step fee payload positive x p (a :: tail)
      (extra := 1) (floor := 0) (by simp) (Nat.zero_le _)
    omega

theorem ineligible (positive : ∀ op, 1 ≤ fee op) (x : S) (p s : List A)
    {extra floor incumbent : Nat} (steps : extra ≤ s.length)
    (safe : floor ≤ payload (run step x (p ++ s)))
    (pruned : incumbent ≤ 1 + bytes fee p + extra + floor) :
    ¬ price step fee payload x (p ++ s) < incumbent :=
  Nat.not_lt_of_ge (Nat.le_trans pruned
    (programBound step fee payload positive x p s steps safe))

-- Equal complete states admit the very same suffix. Explicitly keep both
-- the byte and depth tests so this is sound even with nonuniform fees.
theorem replacePrefix (x : S) (p q s : List A)
    (same : run step x p = run step x q)
    (cheap : bytes fee p ≤ bytes fee q) (short : p.length ≤ q.length)
    {depth budget : Nat} (fits : (q ++ s).length ≤ depth)
    (cap : bytes fee (q ++ s) ≤ budget) :
    (p ++ s).length ≤ depth ∧ bytes fee (p ++ s) ≤ budget ∧
    price step fee payload x (p ++ s) ≤ price step fee payload x (q ++ s) := by
  have eq : run step x (p ++ s) = run step x (q ++ s) := by
    simp only [run, List.foldl_append] at same ⊢
    rw [same]
  rw [bytesAppend] at cap
  simp only [List.length_append, bytesAppend, price, eq] at fits ⊢
  omega

theorem cancelPair (x : S) (p s : List A) (a b : A)
    (inverse : ∀ y, step (step y a) b = y) :
    price step fee payload x (p ++ s) ≤ price step fee payload x (p ++ a :: b :: s) := by
  simp only [price, run, List.foldl_append, List.foldl_cons, inverse, bytesAppend, bytes]
  omega

theorem commutePair (x : S) (p s : List A) (a b : A)
    (commute : ∀ y, step (step y a) b = step (step y b) a) :
    price step fee payload x (p ++ a :: b :: s) =
    price step fee payload x (p ++ b :: a :: s) := by
  simp only [price, run, List.foldl_append, List.foldl_cons, bytesAppend, bytes]
  rw [commute]
  omega
end Programs

section Meeting

variable {S A : Type} (step undo : S → A → S)

theorem walkBack (left : ∀ x a, undo (step x a) a = x) (x : S) (p : List A) :
    run undo (run step x p) p.reverse = x := by
  induction p generalizing x with
  | nil => rfl
  | cons a tail ih =>
    simp only [run, List.foldl_cons, List.reverse_cons, List.foldl_append,
      List.foldl_nil] at ih ⊢
    rw [ih, left]

-- Equivalence holds for every threshold k, so the least achievable number
-- of operations is also preserved. Accepted halves concatenate as u ++
-- v.reverse. A failed intersection excludes even shorter programs.
theorem meetIff (left : ∀ x a, undo (step x a) a = x)
    (right : ∀ x a, step (undo x a) a = x) (x y : S) (l r k : Nat) :
    (∃ p : List A, p.length ≤ l+r ∧ p.length ≤ k ∧ run step x p = y) ↔
    (∃ u v : List A, u.length ≤ l ∧ v.length ≤ r ∧ u.length + v.length ≤ k ∧
      run step x u = run undo y v) := by
  constructor
  · rintro ⟨p,limit,budget,rfl⟩
    refine ⟨p.take l,(p.drop l).reverse,?_,?_,?_,?_⟩
    · rw [List.length_take]; omega
    · rw [List.length_reverse, List.length_drop]; omega
    · rw [List.length_reverse, List.length_drop, List.length_take]; omega
    · have join : run step x p = run step (run step x (p.take l)) (p.drop l) := by
        simp only [run, ← List.foldl_append, List.take_append_drop]
      rw [join, walkBack step undo left]
  · rintro ⟨u,v,hu,hv,budget,meet⟩
    refine ⟨u ++ v.reverse,?_,?_,?_⟩
    · rw [List.length_append, List.length_reverse]; omega
    · rw [List.length_append, List.length_reverse]; omega
    · have join : run step x (u ++ v.reverse) = run step (run step x u) v.reverse :=
        List.foldl_append
      rw [join, meet, walkBack undo step right]

-- Keeping just one shortest path per middle state in each direction
-- preserves every attainable operation threshold.
def Representatives (start : S) (radius : Nat) (paths : List (List A)) :=
  (∀ u ∈ paths, u.length ≤ radius) ∧
  ∀ p : List A, p.length ≤ radius → ∃ u ∈ paths,
    u.length ≤ p.length ∧ run step start u = run step start p

theorem meetRepresentatives (left : ∀ x a, undo (step x a) a = x)
    (right : ∀ x a, step (undo x a) a = x) (x y : S) (l r k : Nat)
    {f b : List (List A)} (fw : Representatives step x l f)
    (bw : Representatives undo y r b) :
    (∃ p : List A, p.length ≤ l+r ∧ p.length ≤ k ∧ run step x p = y) ↔
    (∃ u ∈ f, ∃ v ∈ b, u.length + v.length ≤ k ∧ run step x u = run undo y v) := by
  rw [meetIff step undo left right x y l r k]
  constructor
  · rintro ⟨a,c,ha,hc,fit,hit⟩
    obtain ⟨u,hu,cu,fu⟩ := fw.2 a ha
    obtain ⟨v,hv,cv,bv⟩ := bw.2 c hc
    exact ⟨u,hu,v,hv,by omega,fu.trans (hit.trans bv.symm)⟩
  · rintro ⟨u,hu,v,hv,fit,hit⟩
    exact ⟨u,v,fw.1 u hu,bw.1 v hv,fit,hit⟩

end Meeting

structure Entry where
  paidBytes : Nat
  minExtraSteps : Nat
  terminalFloor : Nat
  measured : Option Nat
  deriving DecidableEq, Repr

def Entry.floor (e : Entry) := e.paidBytes + e.minExtraSteps + e.terminalFloor
def Entry.bound (e : Entry) := e.measured.getD e.floor

-- Each row represents a nonempty family. A measured row pins its cost.
def Entry.allows (e : Entry) (k : Nat) :=
  e.floor ≤ k ∧ ∀ v, e.measured = some v → v = k

def Completion (rows : List Entry) (costs : List Nat) :=
  (∀ k ∈ costs, ∃ e ∈ rows, e.allows k) ∧
  (∀ e ∈ rows, ∃ k ∈ costs, e.allows k)

def Minimum (costs : List Nat) (k : Nat) :=
  k ∈ costs ∧ ∀ c ∈ costs, k ≤ c

def Bracket (rows : List Entry) (low high : Nat) :=
  ∀ costs, Completion rows costs → high ∈ costs ∧ ∀ k ∈ costs, low ≤ k

def check (rows : List Entry) (low high : Nat) : Bool :=
  rows.any (fun e => e.measured == some high) &&
  rows.any (fun e => e.bound == low) &&
  rows.all (fun e => decide (low ≤ e.bound) &&
    match e.measured with
    | none => true
    | some k => decide (e.floor ≤ k ∧ high ≤ k))

variable {rows : List Entry} {low high : Nat}

theorem checkSound (h : check rows low high = true) : Bracket rows low high := by
  simp only [check, Bool.and_eq_true, List.any_eq_true, List.all_eq_true,
    beq_iff_eq, decide_eq_true_eq] at h
  intro costs covered
  constructor
  · obtain ⟨e, mem, yes⟩ := h.1.1
    obtain ⟨k, hc, ok⟩ := covered.2 e mem
    exact (ok.2 high yes).symm ▸ hc
  · intro k hc
    obtain ⟨e, mem, ok⟩ := covered.1 k hc
    apply Nat.le_trans (h.2 e mem).1
    unfold Entry.bound
    cases eq : e.measured with
    | none => exact ok.1
    | some v => exact Nat.le_of_eq (ok.2 v eq)

theorem sandwich (br : Bracket rows low high) {costs : List Nat} {best : Nat}
    (valid : Completion rows costs) (opt : Minimum costs best) :
    low ≤ best ∧ best ≤ high :=
  ⟨(br costs valid).2 best opt.1, opt.2 high (br costs valid).1⟩

theorem closed (br : Bracket rows high high) {costs : List Nat}
    (valid : Completion rows costs) : Minimum costs high := br costs valid

inductive Verdict where
  | yes | no | unknown
  deriving Repr, DecidableEq

def reach (low high target : Nat) : Verdict :=
  if high ≤ target then .yes else if target < low then .no else .unknown

def Reachable (costs : List Nat) (target : Nat) := ∃ k ∈ costs, k ≤ target

theorem reachSound (br : Bracket rows low high) {costs : List Nat}
    (valid : Completion rows costs) (target : Nat) :
    match reach low high target with
    | .yes => Reachable costs target
    | .no => ¬ Reachable costs target
    | .unknown => low ≤ target ∧ target < high := by
  obtain ⟨mem, lb⟩ := br costs valid
  by_cases yes : high ≤ target
  · rw [reach, if_pos yes]
    exact ⟨high, mem, yes⟩
  rw [reach, if_neg yes]
  by_cases no : target < low
  · rw [if_pos no]
    rintro ⟨k,hk,w⟩
    have := lb k hk
    omega
  rw [if_neg no]
  exact ⟨by omega, by omega⟩

-- The checker cannot accept empty or inconsistent evidence. At the
-- level of ledger information, both endpoints are attained by some
-- completion. Extra facts about the codec can narrow that interval.
private theorem completeMap (f : Entry → Nat) (ok : ∀ e ∈ rows, e.allows (f e)) :
    Completion rows (rows.map f) := by
  constructor
  · intro k hk
    obtain ⟨e,mem,rfl⟩ := List.mem_map.mp hk
    exact ⟨e,mem,ok e mem⟩
  · intro e mem
    exact ⟨f e,List.mem_map_of_mem mem,ok e mem⟩

theorem sharp (h : check rows low high = true) :
    (∃ costs, Completion rows costs ∧ Minimum costs low) ∧
    (∃ costs, Completion rows costs ∧ Minimum costs high) := by
  have br := checkSound h
  simp only [check, Bool.and_eq_true, List.any_eq_true, List.all_eq_true,
    beq_iff_eq, decide_eq_true_eq] at h
  have measured : ∀ e ∈ rows, ∀ v, e.measured = some v → e.floor ≤ v ∧ high ≤ v := by
    intro e mem v eq
    have := (h.2 e mem).2
    simpa [eq] using this
  constructor
  · have ok : Completion rows (rows.map Entry.bound) := by
      apply completeMap
      intro e mem
      cases eq : e.measured with
      | none => simp [Entry.bound, Entry.allows, eq]
      | some v => simp [Entry.bound, Entry.allows, eq, (measured e mem v eq).1]
    exact ⟨_,ok,List.mem_map.mpr h.1.2,(br _ ok).2⟩
  · let f := fun e : Entry => e.measured.getD (max high e.floor)
    have both : ∀ e ∈ rows, e.allows (f e) ∧ high ≤ f e := by
      intro e mem
      cases eq : e.measured with
      | none => simp [f, Entry.allows, eq]; omega
      | some v =>
        obtain ⟨lo,hi⟩ := measured e mem v eq
        simp [f, Entry.allows, eq, lo, hi]
    have ok := completeMap f (fun e he => (both e he).1)
    refine ⟨_,ok,(br _ ok).1,?_⟩
    intro k hk
    obtain ⟨e,mem,rfl⟩ := List.mem_map.mp hk
    exact (both e mem).2

theorem unknownSharp (h : check rows low high = true) {target : Nat}
    (verdict : reach low high target = .unknown) :
    (∃ costs, Completion rows costs ∧ Reachable costs target) ∧
    (∃ costs, Completion rows costs ∧ ¬ Reachable costs target) := by
  obtain ⟨⟨a,ca,ma⟩,⟨b,cb,mb⟩⟩ := sharp h
  have bounds := reachSound (checkSound h) ca target
  rw [verdict] at bounds
  change low ≤ target ∧ target < high at bounds
  refine ⟨⟨a,ca,low,ma.1,bounds.1⟩,b,cb,?_⟩
  rintro ⟨k,mem,le⟩
  have := mb.2 k mem
  omega

-- The retained schedule menu may have removed equivalent or pruned
-- descriptions. Every excluded price must be at least some retained price.
theorem liftBound {kept all : List Nat} (br : Bracket rows low high)
    (done : Completion rows kept) (sub : ∀ c ∈ kept, c ∈ all)
    (covers : ∀ c ∈ all, ∃ k ∈ kept, k ≤ c) :
    high ∈ all ∧ ∀ c ∈ all, low ≤ c := by
  obtain ⟨mem,lb⟩ := br kept done
  refine ⟨sub high mem,?_⟩
  intro c hc
  obtain ⟨k,hk,le⟩ := covers c hc
  exact Nat.le_trans (lb k hk) le

-- Independent page intervals compose with fixed framing. Strict selection
-- preserves the old member on a tie.
def retain (prior candidate : Nat) := if candidate < prior then candidate else prior

theorem retainTie (old : Nat) : retain old old = old := by simp [retain]

theorem aggregate (prior framing : Nat) (pages : List (Nat × Nat × Nat))
    (intervals : ∀ p ∈ pages, p.1 ≤ p.2.1 ∧ p.2.1 ≤ p.2.2) :
    let lo := framing + (pages.map Prod.fst).sum
    let opt := framing + (pages.map fun p => p.2.1).sum
    let hi := framing + (pages.map fun p => p.2.2).sum
    retain prior lo ≤ min prior opt ∧ min prior opt ≤ retain prior hi ∧
    retain prior hi ≤ prior := by
  have sum : (pages.map Prod.fst).sum ≤ (pages.map fun p => p.2.1).sum ∧
      (pages.map fun p => p.2.1).sum ≤ (pages.map fun p => p.2.2).sum := by
    induction pages with
    | nil => simp
    | cons p ps ih =>
      have h := intervals p (by simp)
      have g := ih (fun q hq => intervals q (by simp [hq]))
      simp only [List.map_cons, List.sum_cons]
      omega
  simp only [retain]
  split <;> split <;> omega

end MinArc.Frontier

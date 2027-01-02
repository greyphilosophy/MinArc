import Std

namespace MinArc.CorpusOrder

-- Each atom is a position, not a hash of the data. Cut granularity is chosen
-- by the caller. A group is read internally in its original order.
abbrev Region := List Nat
abbrev Plan := List Region

def extend (x : Nat) : Plan → List Plan
  | [] => [[[x]]]
  | r :: rs => [[x] :: r :: rs, (x :: r) :: rs]

def partitions : List Nat → List Plan
  | [] => [[]]
  | x :: xs => (partitions xs).flatMap (extend x)

def proper (p : Plan) := ∀ r ∈ p, r ≠ []

theorem cutsSound {xs : List Nat} {p : Plan} (h : p ∈ partitions xs) :
    p.flatten = xs ∧ proper p := by
  induction xs generalizing p with
  | nil =>
    simp [partitions] at h
    subst p
    simp [proper]
  | cons x xs ih =>
    obtain ⟨q,hq,he⟩ := List.mem_flatMap.mp h
    obtain ⟨eq,ok⟩ := ih hq
    cases q with
    | nil =>
      simp [extend] at he
      subst p
      simp [← eq, proper]
    | cons r rs =>
      simp [extend] at he
      rcases he with rfl | rfl
      · exact ⟨by simp [← eq], by simpa [proper] using ok⟩
      · refine ⟨by simp [← eq], ?_⟩
        intro a ha
        rcases List.mem_cons.mp ha with rfl | ha
        · simp
        · exact ok _ (by simp [ha])

theorem cutsComplete (p : Plan) (ok : proper p) :
    p ∈ partitions p.flatten := by
  induction p with
  | nil => simp [partitions]
  | cons r rs ih =>
    have tail : proper rs := fun a ha => ok a (List.mem_cons_of_mem _ ha)
    have ht := ih tail
    have ne := ok r (by simp)
    clear ok
    induction r with
    | nil => contradiction
    | cons x r ir =>
      rw [List.flatten_cons, List.cons_append, partitions, List.mem_flatMap]
      cases r with
      | nil =>
        refine ⟨rs,ht,?_⟩
        cases rs <;> simp [extend]
      | cons y ys =>
        exact ⟨(y::ys)::rs, ir (by simp), by simp [extend]⟩

-- The fuel is the number of remaining regions. All choices remove exactly
-- one occurrence, including when there are equal-valued regions.
def orders {α : Type} [DecidableEq α] : Nat → List α → List (List α)
  | 0, _ => [[]]
  | n+1, xs => xs.flatMap fun x =>
      (orders n (xs.erase x)).map (x :: ·)

theorem ordersExact {α : Type} [DecidableEq α] (n : Nat) (xs ys : List α) (len : xs.length = n) :
    ys ∈ orders n xs ↔ ys.Perm xs := by
  induction n generalizing xs ys with
  | zero =>
    have : xs = [] := by simpa using len
    simp [this, orders, List.perm_nil]
  | succ n ih =>
    rw [orders, List.mem_flatMap]
    constructor
    · rintro ⟨x,hx,hm⟩
      obtain ⟨zs,hz,rfl⟩ := List.mem_map.mp hm
      have e := (ih (xs.erase x) zs (by rw [List.length_erase_of_mem hx,len]; simp)).mp hz
      exact (List.Perm.cons x e).trans (List.perm_cons_erase hx).symm
    · intro h
      cases ys with
      | nil => have := h.length_eq; simp [len] at this
      | cons x zs =>
        have hx : x ∈ xs := h.mem_iff.mp (by simp)
        have e := (h.trans (List.perm_cons_erase hx)).cons_inv
        exact ⟨x,hx,List.mem_map.mpr ⟨zs,(ih _ _ (by rw [List.length_erase_of_mem hx,len]; simp)).mpr e,rfl⟩⟩

def candidates (xs : List Nat) :=
  (partitions xs).flatMap fun p => orders p.length p

theorem exactMenu (xs : List Nat) (q : Plan) :
    q ∈ candidates xs ↔ ∃ p : Plan, p.flatten = xs ∧ proper p ∧ q.Perm p := by
  rw [candidates, List.mem_flatMap]
  constructor
  · rintro ⟨p,hp,hq⟩
    exact ⟨p,(cutsSound hp).1,(cutsSound hp).2,(ordersExact _ _ _ rfl).mp hq⟩
  · rintro ⟨p,rfl,ok,hq⟩
    exact ⟨p,cutsComplete p ok,(ordersExact _ _ _ rfl).mpr hq⟩


-- Recover the original atom sequence using transmitted order and decoded
-- atom values. The fallback is unreachable for a valid plan.
def lookup {α : Type} (key : Nat) : List Nat → List α → Option α
  | x::xs, y::ys => if key = x then some y else lookup key xs ys
  | _, _ => none

theorem lookupExact {α : Type} (data : Nat → α) (i : Nat)
    (ids : List Nat) (h : i ∈ ids) :
    lookup i ids (ids.map data) = some (data i) := by
  induction ids with
  | nil => contradiction
  | cons x xs ih =>
    by_cases e : i = x
    · simp [e,lookup]
    · simp [lookup,e,ih (by simpa [e] using h)]

def restore {α : Type} (original ids : List Nat) (decoded : List α) :=
  original.map fun i => lookup i ids decoded

theorem roundTrip {α : Type} (data : Nat → α) (xs : List Nat)
    (q : Plan) (h : q ∈ candidates xs) :
    restore xs q.flatten (q.flatten.map data) = (xs.map data).map some := by
  obtain ⟨p,rfl,_,hp⟩ := (exactMenu _ _).mp h
  rw [restore, List.map_map]
  exact List.map_congr_left fun i hi => lookupExact data i _ (hp.flatten.mem_iff.mpr hi)

-- Seed is the unpermuted single region, or the empty plan on empty input.
def seed (xs : List Nat) : Plan := if xs.isEmpty then [] else [xs]

theorem seeded (xs : List Nat) : seed xs ∈ candidates xs := by
  apply (exactMenu _ _).mpr
  refine ⟨seed xs, ?_, ?_, List.Perm.refl _⟩ <;> cases xs <;> simp [seed,proper]

-- The objective can charge a full stateful replay, including all side data.
def choose (price : Plan → Nat) (initial : Plan) : List Plan → Plan
  | [] => initial
  | p::ps =>
    let q := choose price initial ps
    if price p < price q then p else q

theorem best (price : Plan → Nat) (initial : Plan) (ps : List Plan) :
    let q := choose price initial ps
    q ∈ initial::ps ∧ ∀ p ∈ initial::ps, price q ≤ price p := by
  induction ps with
  | nil => simp [choose]
  | cons p ps ih =>
    obtain ⟨mem,le⟩ := ih
    simp only [choose]
    split
    · rename_i lt
      refine ⟨by simp, ?_⟩
      intro a ha
      simp only [List.mem_cons] at ha
      rcases ha with rfl | rfl | ha
      · exact Nat.le_trans (Nat.le_of_lt lt) (le _ (by simp))
      · exact Nat.le_refl _
      · exact Nat.le_trans (Nat.le_of_lt lt) (le _ (by simp [ha]))
    · rename_i ge
      refine ⟨by rcases List.mem_cons.mp mem with hm | hm; exact List.mem_cons.mpr (.inl hm); exact List.mem_cons_of_mem _ (List.mem_cons_of_mem _ hm), ?_⟩
      intro a ha
      simp only [List.mem_cons] at ha
      rcases ha with rfl | rfl | ha
      · exact le _ (by simp)
      · exact Nat.le_of_not_lt ge
      · exact le _ (by simp [ha])

def optimize (price : Plan → Nat) (xs : List Nat) :=
  choose price (seed xs) (candidates xs)

theorem optimum (price : Plan → Nat) (xs : List Nat) :
    optimize price xs ∈ candidates xs ∧
    ∀ p : Plan, p.flatten = xs → proper p → ∀ q : Plan, q.Perm p →
      price (optimize price xs) ≤ price q := by
  have h := best price (seed xs) (candidates xs)
  constructor
  · rcases List.mem_cons.mp h.1 with e | e
    · unfold optimize; rw [e]; exact seeded xs
    · exact e
  · intro p eq ok q perm
    exact h.2 q (List.mem_cons_of_mem _ ((exactMenu _ _).mpr ⟨p,eq,ok,perm⟩))


-- An adaptive predictor and coder are a state machine. Include every part
-- of state that affects future costs, including file framing and termination.
structure Model (S : Type) where
  step : S → Region → S × Nat
  finish : S → Nat

def cost {S : Type} (m : Model S) (s : S) : Plan → Nat
  | [] => m.finish s
  | x::xs => (m.step s x).2 + cost m (m.step s x).1 xs

theorem splice {S : Type} (m : Model S) (s t : S) (a b : Nat)
    (same : s = t) (cheaper : a ≤ b) (suffix : Plan) :
    a + cost m s suffix ≤ b + cost m t suffix := by
  subst t
  exact Nat.add_le_add_right cheaper _

-- A valid lower cost for entering each remaining region in every reachable
-- state gives a bound independent of order. Natural costs are absolute.
def floorCost (lo : Region → Nat) (xs : Plan) := (xs.map lo).sum

theorem invariant (lo : Region → Nat) {xs ys : Plan} (h : xs.Perm ys) :
    floorCost lo xs = floorCost lo ys := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [floorCost] at *; omega
  | swap => simp [floorCost]; omega
  | trans _ _ ih jh => exact ih.trans jh

theorem lower {S : Type} (m : Model S) (lo : Region → Nat)
    (ok : ∀ s x, lo x ≤ (m.step s x).2) (s : S) (xs : Plan) :
    floorCost lo xs ≤ cost m s xs := by
  induction xs generalizing s with
  | nil => simp [floorCost]
  | cons x xs ih =>
    simp only [cost, floorCost, List.map_cons, List.sum_cons]
    exact Nat.add_le_add (ok s x) (ih _)

theorem prune {S : Type} (m : Model S) (lo : Region → Nat)
    (ok : ∀ s x, lo x ≤ (m.step s x).2) (s : S) (paid incumbent : Nat)
    (left : Plan) (bound : incumbent ≤ paid + floorCost lo left)
    (suffix : Plan) (perm : suffix.Perm left) :
    incumbent ≤ paid + cost m s suffix := by
  rw [← invariant lo perm] at bound
  exact Nat.le_trans bound (Nat.add_le_add_left (lower m lo ok s suffix) _)

-- Bellman certificate. A potential need only satisfy each local inequality.
-- A state may be the last region, a longer history or a full decoder state.
def removeOne {α : Type} [DecidableEq α] (xs : List α) (x : α) := xs.erase x

theorem removeHead {α : Type} [DecidableEq α] {xs ys : List α} {x : α}
    (h : (x::xs).Perm ys) : xs.Perm (removeOne ys x) := by
  simpa [removeOne] using h.erase x

def admissible {S : Type} (m : Model S) (v : S → Plan → Nat) :=
  (∀ s, v s [] ≤ m.finish s) ∧
  ∀ s rest x, x ∈ rest →
    v s rest ≤ (m.step s x).2 + v (m.step s x).1 (removeOne rest x)

theorem bellman {S : Type} (m : Model S) (v : S → Plan → Nat)
    (ok : admissible m v) (s : S) (left suffix : Plan)
    (h : suffix.Perm left) : v s left ≤ cost m s suffix := by
  induction suffix generalizing s left with
  | nil => rw [← h.nil_eq]; exact ok.1 s
  | cons x xs ih =>
    have hx : x ∈ left := h.mem_iff.mp (by simp)
    have tail := removeHead h
    exact Nat.le_trans (ok.2 s left x hx) (Nat.add_le_add_left (ih _ _ tail) _)

theorem tight {S : Type} (m : Model S) (v : S → Plan → Nat)
    (ok : admissible m v) (s : S) (left winner : Plan)
    (valid : winner.Perm left) (hit : cost m s winner = v s left) :
    winner.Perm left ∧ ∀ q : Plan, q.Perm left → cost m s winner ≤ cost m s q :=
  ⟨valid,fun q h => hit ▸ bellman m v ok s left q h⟩


-- Same remaining set and last region, different cost for the same next
-- symbol. Remembering the first symbol suffices to invalidate last-only DP.
def memory : Model (Option Region) where
  step s r := (s.or (some r), if s = some [0] ∧ r = [3] then 7 else 0)
  finish _ := 0

theorem historyMatters :
    cost memory none [[0],[1],[2]] = cost memory none [[1],[0],[2]] ∧
    cost memory none [[0],[1],[2],[3]] ≠ cost memory none [[1],[0],[2],[3]] := by
  decide

-- The measured list has exactly one entry per enumerated plan, in order.
-- No default cost is assigned to an unevaluated candidate.
def checked (xs : List Nat) (ledger : List (Plan × Nat)) (q : Plan) (n : Nat) :=
  ledger.map Prod.fst = candidates xs ∧ (q,n) ∈ ledger ∧
    ledger.all (fun row => decide (n ≤ row.2)) = true

theorem measuredOptimal (xs : List Nat) (ledger : List (Plan × Nat))
    (q : Plan) (n : Nat) (h : checked xs ledger q n) :
    q ∈ candidates xs ∧ ∀ p : Plan, p ∈ candidates xs →
      ∃ k, (p,k) ∈ ledger ∧ n ≤ k := by
  rw [← h.1]
  constructor
  · exact List.mem_map.mpr ⟨(q,n),h.2.1,rfl⟩
  · intro p hp
    obtain ⟨⟨a,k⟩,hk,rfl⟩ := List.mem_map.mp hp
    exact ⟨k,hk,of_decide_eq_true (List.all_eq_true.mp h.2.2 _ hk)⟩

end MinArc.CorpusOrder

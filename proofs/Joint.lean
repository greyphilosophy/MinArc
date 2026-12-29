import proofs.Knowledge

namespace MinArc.Joint
open MinArc.V1

-- Two externally delimited outputs share a single V1 body. Pay for the cut
-- in the wire itself: each 255 continues the count, then a byte below 255.
def header (n : Nat) : Bytes :=
  if n < 255 then [UInt8.ofNat n] else 255 :: header (n - 255)
termination_by n
decreasing_by omega

def parse : Bytes → Option (Nat × Bytes)
  | [] => none
  | b :: rest =>
    if b = 255 then (parse rest).map (fun (n,p) => (255+n,p))
    else some (b.toNat,rest)

theorem parse_header (n : Nat) (p : Bytes) :
    parse (header n ++ p) = some (n,p) := by
  rw [header]
  split
  · next small =>
    have e : (UInt8.ofNat n).toNat = n := Nat.mod_eq_of_lt (by omega)
    have ne : UInt8.ofNat n ≠ 255 := by
      intro h
      rw [h] at e
      change 255 = n at e
      omega
    simp [parse, ne, e]
  · next large =>
    rw [List.cons_append, parse, if_pos rfl, parse_header (n-255) p]
    change some (255+(n-255),p) = _
    rw [show 255+(n-255) = n by omega]
termination_by n
decreasing_by omega

def readPair (w : Bytes) : Option (Bytes × Bytes) := do
  let (n,p) ← parse w
  let z ← decode p
  if n ≤ z.length then some (z.take n, z.drop n) else none

theorem recover (x y p : Bytes) (ok : decode p = some (x ++ y)) :
    readPair (header x.length ++ p) = some (x,y) := by
  simp [readPair, parse_header, ok]

def PairOptimal (x y w : Bytes) : Prop :=
  readPair w = some (x,y) ∧ ∀ p, readPair p = some (x,y) → w.length ≤ p.length

-- A successful parse uniquely determines the bytes consumed by the header.
theorem parse_exact (w : Bytes) (n : Nat) (p : Bytes)
    (ok : parse w = some (n,p)) : w = header n ++ p := by
  induction w generalizing n with
  | nil => contradiction
  | cons b rest ih =>
    rw [parse] at ok
    split at ok
    · next full =>
      subst b
      cases e : parse rest with
      | none => simp [e] at ok
      | some pair =>
        obtain ⟨k,t⟩ := pair
        rw [e] at ok
        change some (255+k,t) = some (n,p) at ok
        cases ok
        rw [header, if_neg (by omega), show 255+k-255=k by omega, List.cons_append]
        exact congrArg (fun s => (255 : UInt8) :: s) (ih k e)
    · next ne =>
      cases ok
      have h : b.toNat < 255 := by
        have lt : b.toNat < 256 := b.toNat_lt
        have neq : b.toNat ≠ 255 := by
          intro e
          apply ne
          rw [← UInt8.ofNat_toNat (x := b), e]
          rfl
        omega
      rw [header, if_pos h, UInt8.ofNat_toNat]
      rfl

theorem body_bound (x y w : Bytes) (ok : readPair w = some (x,y)) :
    (header x.length).length + minLength (x ++ y) ≤ w.length := by
  unfold readPair at ok
  cases e : parse w with
  | none => simp [e] at ok
  | some pair =>
    obtain ⟨n,p⟩ := pair
    cases f : decode p with
    | none => simp [e,f] at ok
    | some z =>
      by_cases h : n ≤ z.length
      · simp [e,f,h] at ok
        obtain ⟨rfl,rfl⟩ := ok
        rw [List.take_append_drop, List.length_take, Nat.min_eq_left h,
            parse_exact w n p e, List.length_append]
        exact Nat.add_le_add_left ((exact_length z).2 p f) _
      · simp [e,f,h] at ok

def bestPair (x y : Bytes) := header x.length ++ solve (x ++ y)

theorem pair_price (x y : Bytes) :
    (bestPair x y).length = (header x.length).length + minLength (x ++ y) := by
  rw [bestPair, List.length_append, length_agrees]

theorem bestPair_spec (x y : Bytes) : PairOptimal x y (bestPair x y) := by
  refine ⟨recover x y _ (solve_optimal _).1, ?_⟩
  intro w ok
  rw [pair_price]
  exact body_bound x y w ok

theorem break_even (x y : Bytes) :
    (∃ w, readPair w = some (x,y) ∧ w.length < minLength x + minLength y) ↔
      (header x.length).length + minLength (x ++ y) < minLength x + minLength y := by
  constructor
  · rintro ⟨w, ok, win⟩
    exact Nat.lt_of_le_of_lt (body_bound x y w ok) win
  · intro win
    exact ⟨bestPair x y, (bestPair_spec x y).1, by rw [pair_price]; exact win⟩

-- A single copy of a progression, duplicated by SAVE then CONCAT.
def duplicate (n b : UInt8) : Bytes := [4,3,9,2,n,b]

theorem sharing_wins (n b : UInt8) (lo : 3 ≤ n.toNat) (hi : n.toNat < 255)
    (nz : b ≠ 0) :
    let x := scan 0 (List.replicate n.toNat b)
    (bestPair x x).length ≤ 7 ∧ 7 < minLength x + minLength x := by
  let x := scan 0 (List.replicate n.toNat b)
  have count : ∀ (bs : Bytes) (v : UInt8), (scan v bs).length = bs.length := by
    intro bs
    induction bs with
    | nil => intro; rfl
    | cons a bs ih => intro; simp [scan, ih]
  have small : x.length < 255 := by
    unfold x; rw [count, List.length_replicate]; exact hi
  have body : decode (duplicate n b) = some (x ++ x) := by
    change some (scan 0 (List.replicate n.toNat b ++ []) ++
      scan 0 (List.replicate n.toNat b ++ [])) = _
    rw [List.append_nil]
  constructor
  · have bound := (bestPair_spec x x).2 _ (recover x x _ body)
    rw [header, if_pos small] at bound
    exact bound
  · rw [progression_length n b lo nz]; decide

-- Finite portfolios. A menu lists interchangeable choices for each output.
-- IDs refer to positions in the setup table. Each list includes every
-- transitive dependency. Local costs include residuals, calls and framing.
structure Choice where
  localCost : Nat
  needs : List Nat
  deriving Repr, DecidableEq

abbrev Plan := List Choice
abbrev Menu := List Plan

def cost (setup : List Nat) (p : Plan) : Nat :=
  (p.map Choice.localCost).sum + (setup.zipIdx.map fun (fee,i) =>
    if p.any (fun c => c.needs.contains i) then fee else 0).sum

def valid (setup : List Nat) (p : Plan) : Bool :=
  p.all fun c => c.needs.all fun i => i < setup.length

def plans : Menu → List Plan
  | [] => [[]]
  | options :: rest => options.flatMap fun c => (plans rest).map (c :: ·)

def fitsMenu : Menu → Plan → Prop
  | [], [] => True
  | cs :: rest, c :: p => c ∈ cs ∧ fitsMenu rest p
  | _, _ => False

theorem complete (m : Menu) (p : Plan) : p ∈ plans m ↔ fitsMenu m p := by
  induction m generalizing p with
  | nil => cases p <;> simp [plans, fitsMenu]
  | cons cs m ih =>
    cases p <;> simp [plans, fitsMenu, List.mem_flatMap, List.mem_map, ih]

def allowed (fees : List Nat) (m : Menu) (p : Plan) :=
  fitsMenu m p ∧ valid fees p = true

def choose (fees : List Nat) : List Plan → Plan → Plan
  | [], seed => seed
  | p :: rest, seed =>
    choose fees rest (if cost fees p < cost fees seed then p else seed)

theorem choose_spec (fees : List Nat) (ps : List Plan) (seed : Plan) :
    (choose fees ps seed = seed ∨ choose fees ps seed ∈ ps) ∧
    cost fees (choose fees ps seed) ≤ cost fees seed ∧
    ∀ q ∈ ps, cost fees (choose fees ps seed) ≤ cost fees q := by
  induction ps generalizing seed with
  | nil => simp [choose]
  | cons p ps ih =>
    rw [choose]
    split
    · next cheaper =>
      obtain ⟨mem, le, bound⟩ := ih p
      refine ⟨.inr (List.mem_cons.mpr mem), Nat.le_trans le (Nat.le_of_lt cheaper), ?_⟩
      intro q h
      rcases List.mem_cons.mp h with rfl | h
      · exact le
      · exact bound q h
    · next keep =>
      obtain ⟨mem, le, bound⟩ := ih seed
      refine ⟨mem.imp_right (List.mem_cons_of_mem _), le, ?_⟩
      intro q h
      rcases List.mem_cons.mp h with rfl | h
      · exact Nat.le_trans le (Nat.le_of_not_lt keep)
      · exact bound q h

-- Supply a valid baseline such as all direct encodings. Ties keep it.
def select (fees : List Nat) (m : Menu) (seed : Plan) :=
  choose fees ((plans m).filter (valid fees)) seed

theorem select_optimal (fees : List Nat) (m : Menu) (seed : Plan)
    (h : allowed fees m seed) :
    allowed fees m (select fees m seed) ∧
    ∀ q, allowed fees m q → cost fees (select fees m seed) ≤ cost fees q := by
  have member (q : Plan) : q ∈ (plans m).filter (valid fees) ↔ allowed fees m q := by
    rw [List.mem_filter, complete]; rfl
  obtain ⟨mem, _, bound⟩ := choose_spec fees ((plans m).filter (valid fees)) seed
  unfold select
  constructor
  · rcases mem with eq | mem
    · rw [eq]; exact h
    · exact (member _).mp mem
  · exact fun q ok => bound q ((member q).mpr ok)

theorem joint_exists (fees : List Nat) (m : Menu) (h : ∃ p, allowed fees m p) :
    ∃ p, allowed fees m p ∧ ∀ q, allowed fees m q → cost fees p ≤ cost fees q := by
  obtain ⟨seed, ok⟩ := h
  exact ⟨select fees m seed, select_optimal fees m seed ok⟩

#print axioms bestPair_spec
#print axioms break_even
#print axioms sharing_wins
#print axioms joint_exists
end MinArc.Joint

import Std

namespace MinArc.Bank

-- Every price is a complete framed length including the path identifier.
def cheapest (old : Nat) : List Nat → Nat
  | [] => old
  | x :: xs => min x (cheapest old xs)

theorem minimum (old : Nat) (xs : List Nat) :
    cheapest old xs ∈ old :: xs ∧ ∀ n ∈ old :: xs, cheapest old xs ≤ n := by
  induction xs with
  | nil => simp [cheapest]
  | cons a xs ih =>
    rcases ih with ⟨mem,lb⟩
    rw [cheapest]
    constructor
    · rcases Nat.le_total a (cheapest old xs) with h | h
      · simp [Nat.min_eq_left h]
      · rw [Nat.min_eq_right h]
        simp only [List.mem_cons] at mem ⊢
        exact mem.imp_right Or.inr
    · intro n hn
      by_cases h : n = a
      · exact h.symm ▸ Nat.min_le_left _ _
      · apply Nat.le_trans (Nat.min_le_right _ _)
        apply lb
        simp only [List.mem_cons] at hn ⊢
        exact hn.imp_right (fun e => e.resolve_left h)

variable {S X : Type}
-- Local choices affect the bill, never the next state. The source block is
-- fixed. Every allowed decoder must recover it before updating the bank.
structure Bank (S X : Type) where
  step : S → X → S
  old : S → X → Nat
  costs : S → X → List Nat

def prices (b : Bank S X) : S → List X → List Nat
  | _, [] => []
  | s, x :: xs => cheapest (b.old s x) (b.costs s x) :: prices b (b.step s x) xs

def feasible (b : Bank S X) : S → List X → List Nat → Prop
  | _, [], [] => True
  | s, x :: xs, c :: cs =>
    c ∈ b.old s x :: b.costs s x ∧ feasible b (b.step s x) xs cs
  | _, _, _ => False

theorem global_minimum (b : Bank S X) (s : S) (xs : List X) :
    feasible b s xs (prices b s xs) ∧
      ∀ cs, feasible b s xs cs → (prices b s xs).sum ≤ cs.sum := by
  induction xs generalizing s with
  | nil =>
    refine ⟨trivial, ?_⟩
    intro cs _
    exact Nat.zero_le _
  | cons x xs ih =>
    obtain ⟨ok,low⟩ := ih (b.step s x)
    have m := minimum (b.old s x) (b.costs s x)
    refine ⟨⟨m.1,ok⟩, ?_⟩
    intro cs h
    cases cs with
    | nil => contradiction
    | cons c cs => exact Nat.add_le_add (m.2 c h.1) (low cs h.2)

-- A decoder can regenerate history even on a chunk sent by a different codec.
theorem carry (step : S → X → S) (s : S) (prefixBytes chunk : List X) :
    (prefixBytes ++ chunk).foldl step s = chunk.foldl step (prefixBytes.foldl step s) :=
  List.foldl_append

-- Model a transmitted stream as the selected path together with its payload.
-- This proof needs only the local codec round trip, not invertibility of step.
def replay (step : S → X → S) (read : S → Nat → X) : S → List Nat → List X × S
  | s, [] => ([],s)
  | s, p :: ps =>
    let x := read s p
    let rest := replay step read (step s x) ps
    (x :: rest.1,rest.2)

theorem synchronized (step : S → X → S) (read : S → Nat → X)
    (s : S) (xs : List X) (ps : List Nat)
    (localOK : (replay step read s ps).1 = xs) :
    (replay step read s ps).2 = xs.foldl step s := by
  subst xs
  induction ps generalizing s with
  | nil => rfl
  | cons p ps ih => exact ih (step s (read s p))

-- Any measured sequence of additional corrections, including a worsening
-- intermediate correction, can be considered without losing the old option.
theorem extend (old : Nat) (depths extra : List Nat) :
    cheapest old (depths ++ extra) ≤ cheapest old depths := by
  have h := (minimum old depths).1
  apply (minimum old (depths ++ extra)).2
  simp only [List.mem_cons, List.mem_append] at h ⊢
  exact h.imp_right Or.inl

-- Signed fixed-point forecast discrepancy. tdiv truncates toward zero.
def update (t scale pred : Int) (y : Bool) :=
  t - t.tdiv 32 + (if y then scale else 0) - pred

theorem discrepancy (t scale pred : Int) (y : Bool) :
    update t scale pred y - (t - t.tdiv 32) = (if y then scale else 0) - pred := by
  unfold update
  omega

theorem bounded (t scale pred : Int) (y : Bool)
    (hp : 0 ≤ pred ∧ pred ≤ scale) (h : -32*scale ≤ t ∧ t ≤ 32*scale) :
    -32*scale ≤ update t scale pred y ∧ update t scale pred y ≤ 32*scale := by
  unfold update
  rw [Int.tdiv_eq_ediv]
  have : Int.sign 32 = 1 := by decide
  rw [this]
  split <;> split <;> omega

-- Newest completed gap first. Forgetting older observations commutes
-- with online insertion, and truncation does not turn extrema into laws.
def keep (k : Nat) (gaps : List Nat) := gaps.take k

theorem rolling (k g : Nat) (xs : List Nat) :
    keep k (g :: keep k xs) = keep k (g :: xs) := by
  cases k with
  | zero => rfl
  | succ k => simp [keep, List.take_take, Nat.min_eq_left]

theorem retention (old recent lifetime : Nat) :
    cheapest old [recent,lifetime] ≤ old ∧
    cheapest old [recent,lifetime] ≤ recent ∧
    cheapest old [recent,lifetime] ≤ lifetime := by
  simp only [cheapest]
  omega

-- A selector can inspect the current block and bank. Any selector yields
-- the same decoder state if its chosen local codec is lossless.
def send (step : S → X → S) (write : S → X → Nat) : S → List X → List Nat
  | _, [] => []
  | s, x :: xs => write s x :: send step write (step s x) xs

theorem roundtrip (step : S → X → S) (write : S → X → Nat) (read : S → Nat → X)
    (inv : ∀ s x, read s (write s x) = x) (s : S) (xs : List X) :
    replay step read s (send step write s xs) = (xs, xs.foldl step s) := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp only [send, replay, inv, ih, List.foldl_cons]

#print axioms roundtrip
#print axioms global_minimum
#print axioms carry
#print axioms synchronized
#print axioms extend
#print axioms bounded
#print axioms rolling
#print axioms retention
end MinArc.Bank

namespace MinArc.Bank

-- Newest timestamps first. Differencing before truncation is equivalent
-- to storing four completed distances and just the last timestamp.
def gaps : List Nat → List Nat
  | a :: b :: xs => (a-b) :: gaps (b :: xs)
  | _ => []

def push (k : Nat) (now : Nat) (last : Option Nat) (history : List Nat) :=
  match last with
  | none => []
  | some t => keep k ((now-t) :: history)

theorem gap_update (k now : Nat) (times : List Nat) :
    push k now times.head? (keep k (gaps times)) = keep k (gaps (now :: times)) := by
  cases times with
  | nil => simp [gaps, push, keep]
  | cons t ts => exact rolling k (now-t) (gaps (t :: ts))

-- A historical maximum cannot preclude a longer next gap.
theorem later (now bound : Nat) : ∃ t, now < t ∧ bound < t-now :=
  ⟨now+bound+1, by omega⟩

-- A fixed header is shared by all plans, even if their magic bytes differ.
theorem archive_minimum {S X : Type} (b : Bank S X) (s : S) (xs : List X)
    (fees : Nat) (cs : List Nat) (h : feasible b s xs cs) :
    fees + (prices b s xs).sum ≤ fees + cs.sum :=
  Nat.add_le_add_left ((global_minimum b s xs).2 cs h) fees

#print axioms gap_update
#print axioms archive_minimum
end MinArc.Bank

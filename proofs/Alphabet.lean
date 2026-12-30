import proofs.Splice

namespace MinArc.Alphabet

-- Wild admits every suffix. Zero and one prepend a fixed bit. Fork
-- prepends a coded bit and then uses its corresponding child.
inductive Tree where
  | wild
  | zero (child : Tree)
  | one (child : Tree)
  | fork (left right : Tree)
  deriving DecidableEq, Repr

namespace Tree

def depth : Tree → Nat
  | wild => 0
  | zero t | one t => t.depth + 1
  | fork l r => max l.depth r.depth + 1

def forced : Tree → Option Bool
  | zero _ => some false
  | one _ => some true
  | _ => none

def next : Tree → Bool → Tree
  | wild, _ => wild
  | zero t, _ | one t, _ => t
  | fork l r, b => if b then r else l

-- Tree syntax at remaining height h. At height zero a wild leaf is implicit.
def emit : Nat → Tree → List Bool
  | 0, _ => []
  | _+1, wild => [false,false]
  | h+1, zero t => false :: true :: emit h t
  | h+1, one t => true :: false :: emit h t
  | h+1, fork l r => true :: true :: (emit h l ++ emit h r)

def parse : Nat → List Bool → Option (Tree × List Bool)
  | 0, bs => some (wild,bs)
  | _+1, false :: false :: bs => some (wild,bs)
  | h+1, false :: true :: bs => (parse h bs).map (fun p => (zero p.1,p.2))
  | h+1, true :: false :: bs => (parse h bs).map (fun p => (one p.1,p.2))
  | h+1, true :: true :: bs => do
    let (l,more) ← parse h bs
    let (r,rest) ← parse h more
    return (fork l r,rest)
  | _+1, _ => none

theorem parseEmit (t : Tree) (h : Nat) (fits : t.depth ≤ h) (tail : List Bool) :
    parse h (emit h t ++ tail) = some (t,tail) := by
  induction h generalizing t tail with
  | zero => cases t <;> simp [depth] at fits <;> rfl
  | succ h ih =>
    cases t with
    | wild => rfl
    | zero t | one t =>
      simp [depth] at fits
      simp [emit, parse, ih t fits]
    | fork l r =>
      simp [depth] at fits
      simp [emit, parse, ih l (show l.depth ≤ h by omega), ih r (show r.depth ≤ h by omega)]

def members : Tree → List Bool → Prop
  | _, [] => True
  | wild, _ => True
  | zero t, b :: bs => b = false ∧ members t bs
  | one t, b :: bs => b = true ∧ members t bs
  | fork l r, b :: bs => members (if b then r else l) bs

-- Only admitted paths can be encoded. Even a forced edge advances the trie.
theorem admissible (t : Tree) (bits : List Bool) :
    (∃ code, Splice.dropForced forced next t bits = some code) ↔ members t bits := by
  induction bits generalizing t with
  | nil => simp [Splice.dropForced, members]
  | cons b bs ih =>
    cases t with
    | wild =>
      have ok := (ih wild).mpr (by cases bs <;> simp [members])
      obtain ⟨code,h⟩ := ok
      simp [Splice.dropForced, forced, next, h, members]
    | zero t | one t =>
      cases b <;> simp [Splice.dropForced, forced, next, members, ih]
    | fork l r =>
      cases b <;> simp [Splice.dropForced, forced, next, members, ← ih] <;> constructor
      all_goals first | (rintro ⟨_,a,h,_⟩; exact ⟨a,h⟩) | (rintro ⟨a,h⟩; exact ⟨_,a,h,rfl⟩)

-- Combine trie traversal with any deterministic predictor update.
variable {S : Type}

def advance (update : S → Bool → S) (s : Tree × S) (b : Bool) :=
  (next s.1 b, update s.2 b)

theorem projected (update : S → Bool → S) (state : Tree × S) (bs : List Bool) :
    (bs.foldl (advance update) state).2 = bs.foldl update state.2 := by
  induction bs generalizing state with
  | nil => rfl
  | cons b bs ih => exact ih (advance update state b)

theorem sync (update : S → Bool → S) (s : Tree × S) (bs code tail : List Bool)
    (ok : Splice.dropForced (fun q => forced q.1) (advance update) s bs = some code) :
    (Splice.expand (fun q => forced q.1) (advance update) bs.length s (code ++ tail)).map
      (fun out => (out.1, out.2.1.2, out.2.2)) = some (bs, bs.foldl update s.2, tail) := by
  rw [Splice.synchronized _ _ _ _ _ _ ok]
  simp [projected]

end Tree
end MinArc.Alphabet

namespace MinArc.Alphabet

-- The outer code distinguishes unrestricted leaves, short names for
-- eight installed masks, literal tries and recursive temporal splits.
inductive Schedule where
  | free
  | named (a b c : Bool)
  | custom (t : Tree)
  | split (left right : Schedule)
  deriving DecidableEq, Repr

namespace Schedule

def emit : Schedule → List Bool
  | free => [false]
  | named a b c => [true,true,false,a,b,c]
  | custom t => true :: true :: true :: t.emit 8
  | split l r => true :: false :: (l.emit ++ r.emit)

def valid : Schedule → Nat → Prop
  | free, _ | named .., _ => True
  | custom t, _ => t.depth ≤ 8
  | split l r, n => 128 ≤ n ∧ l.valid (n/2) ∧ r.valid (n-n/2)

-- Fuel is a structural bound. Splits are legal only above the minimum
-- region size. Each child receives strictly fewer bytes.
def parse : Nat → Nat → List Bool → Option (Schedule × List Bool)
  | 0, _, _ => none
  | _+1, _, false :: rest => some (free,rest)
  | _+1, _, true :: true :: false :: a :: b :: c :: rest =>
    some (named a b c,rest)
  | _+1, _, true :: true :: true :: rest =>
    (Tree.parse 8 rest).map (fun p => (custom p.1,p.2))
  | fuel+1, n, true :: false :: rest =>
    if n < 128 then none else do
      let (l,more) ← parse fuel (n/2) rest
      let (r,last) ← parse fuel (n-n/2) more
      return (split l r,last)
  | _, _, _ => none

theorem parseEmit (s : Schedule) (n fuel : Nat) (bound : n < fuel)
    (ok : s.valid n) (tail : List Bool) :
    parse fuel n (s.emit ++ tail) = some (s,tail) := by
  induction s generalizing n fuel tail with
  | free | named => cases fuel with
    | zero => omega
    | succ _ => rfl
  | custom t =>
    cases fuel with
    | zero => omega
    | succ _ =>
      simp [valid] at ok
      simp [emit,parse,Tree.parseEmit t 8 ok]
  | split l r il ir =>
    cases fuel with
    | zero => omega
    | succ f =>
      simp [valid] at ok
      have left := il (n/2) f (by omega) ok.2.1
      have right := ir (n-n/2) f (by omega) ok.2.2
      simp [emit,parse,show ¬n < 128 by omega,left,right]

theorem price (l r : Schedule) :
    (split l r).emit.length = 2 + l.emit.length + r.emit.length := by
  simp [emit]
  omega

end Schedule
end MinArc.Alphabet

namespace MinArc.Alphabet
open MinArc.Witness

-- All amounts are measured in bits until the final archive comparison.
def archiveBits (selectors rules arithmetic padding : Nat) :=
  (143 + 48 + 40 + 123) * 8 + selectors + rules + arithmetic + 192 * 2 + 32 + padding

theorem calgaryAccounting :
    archiveBits 261 0 4983009 2 = 623315 * 8 ∧
    archiveBits 259 839 4981875 3 = 623278 * 8 ∧
    623278 + 37 = (623315 : Nat) := by decide

-- Conditional on the observed reconstruction in the shared installed language.
theorem calgaryGain {D X : Type} (L : Language D X) (x : X)
    (replay : Valid L x 623278) :
    ¬ Optimal L x 623315 ∧ ∀ o, Optimal L x o → 37 ≤ 623315 - o :=
  counterexample replay (by decide)

end MinArc.Alphabet

import proofs.Alphabet

namespace MinArc.Derived

-- Keys combine zero, one or two previous bytes with the current trie node.
-- For one such key and child, dates are one-based, zero means unseen.
def recent (now width stamp : Nat) : Bool :=
  decide (stamp ≠ 0 ∧ now - stamp ≤ width)

theorem lastSeen (now width : Nat) (dates : List Nat) :
    recent now width (dates.foldr max 0) = true ↔
      ∃ date ∈ dates, recent now width date = true := by
  induction dates with
  | nil => simp [recent]
  | cons d ds ih =>
    simp only [List.foldr_cons,List.mem_cons, or_and_right, exists_or, exists_eq_left, ← ih]
    simp only [recent, decide_eq_true_eq]
    omega

def single (zero one : Bool) : Option Bool :=
  if zero == one then none else some one

theorem exclusive (zero one b : Bool) :
    single zero one = some b ↔ (if b then one else zero) = true ∧
      (if b then zero else one) = false := by
  cases zero <;> cases one <;> cases b <;> decide

-- The decoder never assumes a missing child will stay missing.
-- An encoder may send a hard rule only if all inferred bits agree.
structure View where
  now : Nat
  width : Nat
  last : Bool → Nat
  installed : Option Bool

def infer (v : View) : Option Bool :=
  v.installed.orElse (fun _ =>
    single (recent v.now v.width (v.last false)) (recent v.now v.width (v.last true)))

variable {S : Type}

theorem reject (view : S → View) (step : S → Bool → S)
    (s : S) (pred actual : Bool) (rest : List Bool)
    (h : infer (view s) = some pred) (bad : pred ≠ actual) :
    Splice.dropForced (infer ∘ view) step s (actual :: rest) = none := by
  simp [Splice.dropForced, h, bad]

-- S includes history, predictor updates, calibration and the schedule cursor.
-- The exact decoded state determines all future masks without transmitting it.
theorem causal (view : S → View) (step : S → Bool → S)
    (s : S) (xs code tail : List Bool)
    (ok : Splice.dropForced (infer ∘ view) step s xs = some code) :
    Splice.expand (infer ∘ view) step xs.length s (code ++ tail) =
      some (xs, xs.foldl step s, tail) ∧
    (Splice.expand (infer ∘ view) step xs.length s (code ++ tail)).map
      (fun out => infer (view out.2.1)) = some (infer (view (xs.foldl step s))) := by
  rw [Splice.synchronized _ _ _ _ _ _ ok]
  exact ⟨rfl,rfl⟩

-- Integer odds correction for a singleton. A soft hint must keep both
-- outcomes encodable, including previously unseen exceptions.
def total : Nat := 2^30
-- The native correction must be defined before clipping its result.
theorem arithmeticBounds (q ratio : Nat) (hq : 0 < q) (hu : q < total)
    (hr : ratio ≤ 32768) :
    0 < (q * 4096 + (total-q) * ratio + 2048) / 4096 ∧
    q * 4096 + (total-q) * ratio + 2048 < 2^64 ∧ q * total < 2^64 := by
  have bound := Nat.mul_le_mul_left (total-q) hr
  unfold total at *
  omega

theorem aging (pred obs q : Nat) (exception : Bool)
    (h : pred + obs ≤ 2^24) (hq : q ≤ total) :
    let p := pred + q / 16384
    let o := obs + if exception then 65536 else 0
    p + o < 2^32 ∧ (if p + o > 2^24 then p/2 + o/2 else p + o) ≤ 2^24 := by
  unfold total at hq
  dsimp
  split <;> split <;> omega

def adjust (q ratio : Nat) :=
  let denominator := (q * 4096 + (total-q) * ratio + 2048) / 4096
  min (total-1) (max 1 (q * total / denominator))

theorem escape (q ratio : Nat) :
    0 < adjust q ratio ∧ adjust q ratio < total ∧
    0 < total - adjust q ratio ∧ total - adjust q ratio < total := by
  simp only [adjust, total, Nat.reducePow, Nat.reduceSub]
  omega

inductive Plan where
  | pass
  | hard (hi lo : Bool)
  | split (l r : Plan)
  deriving DecidableEq, Repr

namespace Plan
def emit : Plan → List Bool
  | pass => [false]
  | hard a b => [true,true,a,b]
  | split l r => true :: false :: (l.emit ++ r.emit)

def valid : Plan → Nat → Prop
  | pass, _ | hard .., _ => True
  | split l r, n => 128 ≤ n ∧ l.valid (n/2) ∧ r.valid (n-n/2)

def parse : Nat → Nat → List Bool → Option (Plan × List Bool)
  | 0, _, _ => none
  | _+1, _, false :: rest => some (pass,rest)
  | _+1, _, true :: true :: a :: b :: rest => some (hard a b,rest)
  | fuel+1, n, true :: false :: rest =>
    if n < 128 then none else do
      let (l,more) ← parse fuel (n/2) rest
      let (r,last) ← parse fuel (n-n/2) more
      return (split l r,last)
  | _, _, _ => none

theorem parseEmit (s : Plan) (n fuel : Nat) (bound : n < fuel)
    (ok : s.valid n) (tail : List Bool) :
    parse fuel n (s.emit ++ tail) = some (s,tail) := by
  induction s generalizing n fuel tail with
  | pass | hard => cases fuel with
    | zero => omega
    | succ _ => rfl
  | split l r il ir =>
    cases fuel with
    | zero => omega
    | succ f =>
      simp [valid] at ok
      have left := il (n/2) f (by omega) ok.2.1
      have right := ir (n-n/2) f (by omega) ok.2.2
      simp [emit,parse,show ¬n < 128 by omega,left,right]

-- A one-bit soft flag, hard program and pre-existing recursive alphabet
-- precede each interval. Neither parser consumes any arithmetic tail.
theorem combined (p : Plan) (a : Alphabet.Schedule) (soft : Bool) (n : Nat)
    (hp : p.valid n) (ha : a.valid n) (tail : List Bool) :
    (do
      let flag :: rest := soft :: (p.emit ++ a.emit ++ tail) | none
      let (q,more) ← parse (n+1) n rest
      let (r,last) ← Alphabet.Schedule.parse (n+1) n more
      some (flag,q,r,last)) = some (soft,p,a,tail) := by
  simp [parseEmit p n (n+1) (by omega) hp,
        Alphabet.Schedule.parseEmit a n (n+1) (by omega) ha]

end Plan
end MinArc.Derived

namespace MinArc.Derived
open MinArc.Witness

-- The model and arithmetic coding procedure are held fixed across
-- candidate selection. This lemma covers any two charged partitions.
theorem breakEven (oldData newData oldRules newRules oldTags newTags
    oldPadding newPadding common : Nat) :
    common + newData + newRules + newTags + newPadding <
      common + oldData + oldRules + oldTags + oldPadding ↔
    newData + newRules + newTags + newPadding <
      oldData + oldRules + oldTags + oldPadding := by omega

-- The 192 interval terminations, native header, outer directory and frame
-- are included in archiveBits. All sizes below are conditional on replay.
theorem calgaryAccounting :
    Alphabet.archiveBits 267 1342 4980882 5 = 623218 * 8 ∧
    4981875 - 4980882 = (993 : Nat) ∧
    993 = (1342 - 839) + (267 - 259) + (5 - 3) + 60 * (8 : Nat) := by decide

theorem calgaryGain {D X : Type} (L : Language D X) (x : X)
    (verified : Valid L x 623218) :
    ¬ Optimal L x 623278 ∧ ∀ o, Optimal L x o → 60 ≤ 623278 - o :=
  counterexample verified (by decide)

end MinArc.Derived

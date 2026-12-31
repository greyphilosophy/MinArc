import Init

namespace LearnedGrammar

-- Low index wins ties. Each statistic is computed on decoded words.
def best (a b c : Nat) : Nat :=
  if b > a then (if c > b then 2 else 1) else (if c > a then 2 else 0)

def read (a b c k : Nat) := if k = 0 then a else if k = 1 then b else c

theorem strongest (a b c : Nat) :
    best a b c ≤ 2 ∧ ∀ k, read a b c k ≤ read a b c (best a b c) := by
  unfold best
  split <;> split <;> constructor
  all_goals try omega
  all_goals
    intro k
    simp [read]
    split <;> first | omega | (split <;> omega)

-- The delayed boundary statistic requires exactly three completed successors.
theorem delayed (pos : Nat) (ok : 8 ≤ pos) :
    pos - 8 < pos - 6 ∧ pos - 6 < pos - 4 ∧ pos - 4 < pos - 2 ∧
    pos - 2 + 1 < pos := by omega

def advance (left depth votes : Nat) :=
  if left = 0 then (votes,0) else (left-1,depth+1)

theorem lengthBound (l d v : Nat) (h : l+d ≤ 2) (hv : v ≤ 2) :
    (advance l d v).1 + (advance l d v).2 ≤ 2 := by
  unfold advance
  split <;> simp <;> omega

-- Position-relative operands keep the same target modulo 2^16.
def relative (last prior next : Nat) := (last + prior + 4294967296 - next) % 65536

theorem target (last prior next : Nat) (h : next ≤ 16777216) :
    (relative last prior next + next) % 65536 = (last+prior)%65536 := by
  unfold relative
  omega

def remember (m : Nat → Nat) (key head i : Nat) :=
  if i = key % 16384 then head else m i

theorem phrase (m : Nat → Nat) (key head : Nat) :
    remember m key head (key % 16384) = head ∧
    ∀ i, i ≠ key % 16384 → remember m key head i = m i := by
  constructor
  · simp [remember]
  · intro i h
    simp [remember,h]

theorem slots (augment : Bool) :
    20 + (if augment then 3 else 0) + 3 + 1 = (if augment then 27 else 24) := by
  cases augment <;> decide

end LearnedGrammar

import Init

namespace SequenceSearch

-- The next word either extends the previous unit or begins a new one.
structure State where
  depth : Nat
  left : Nat

def advance (s : State) (extensions : Nat) : State :=
  if s.left = 0 then ⟨0,extensions⟩ else ⟨s.depth+1,s.left-1⟩

theorem bounded (s : State) (e : Nat) (hs : s.depth+s.left ≤ 2) (he : e ≤ 2) :
    (advance s e).depth + (advance s e).left ≤ 2 := by
  unfold advance
  split <;> simp <;> omega

theorem consumes (s : State) (e : Nat) (h : 0 < s.left) :
    (advance s e).left < s.left := by
  simp [advance,Nat.ne_of_gt h]
  omega

-- The unsigned C difference truncated to sixteen bits is reversible.
def delta (field operand : Nat) := (field + 65536 - operand) % 65536

theorem restore (f o : Nat) (hf : f < 65536) (ho : o < 65536) :
    (delta f o + o) % 65536 = f := by
  unfold delta
  omega

-- The table is keyed by the previous pair and stores only completed words.
def remember (mem : Nat → Nat) (key word i : Nat) :=
  if i = key % 4096 then word else mem i

theorem recurring (m : Nat → Nat) (k w : Nat) :
    remember m k w (k % 4096) = w ∧
    ∀ i, i ≠ k % 4096 → remember m k w i = m i := by
  constructor
  · simp [remember]
  · intro i hi
    simp [remember, hi]

theorem slots (operand repeatFeature : Nat) (h : operand ≤ 1) (g : repeatFeature ≤ 1) :
    20 + 1 + operand + repeatFeature < 24 := by omega

end SequenceSearch

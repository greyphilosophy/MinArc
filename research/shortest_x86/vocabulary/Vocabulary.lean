import Init

namespace Vocabulary

/-- A row contributes its score to the leaf for its next predicted byte.
    The word's slot is absent from this exact-arithmetic mass function. -/
structure Row where
  nextByte : UInt8
  score : Nat

def mass (c : UInt8) (rows : List Row) : Nat :=
  (rows.map fun r => if r.nextByte = c then r.score else 0).sum

theorem reordering (c : UInt8) {xs ys : List Row} (h : xs.Perm ys) :
    mass c xs = mass c ys := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp only [mass, List.map_cons, List.sum_cons] at *; rw [ih]
  | swap x y zs =>
    simp only [mass, List.map_cons, List.sum_cons]
    omega
  | trans _ _ ih jh => exact ih.trans jh

/-- In contrast, in a code that transmits indices of unequal cost, putting
    the more frequent item in the shorter position weakly decreases cost. -/
theorem swapCost (lo hi short long : Nat) (f : lo ≤ hi) (l : short ≤ long) :
    hi*short + lo*long ≤ hi*long + lo*short := by
  obtain ⟨a, rfl⟩ := Nat.exists_eq_add_of_le f
  obtain ⟨b, rfl⟩ := Nat.exists_eq_add_of_le l
  simp only [Nat.add_mul, Nat.mul_add]
  omega

/-- Until the last distinct insertion, any capacity above the number of
    distinct eligible strings gives the same insertion slot. -/
theorem sameSlots (k d n m : Nat) (h : k < d) (a : d ≤ n) (b : d ≤ m) :
    1 + k % n = 1 + k % m := by
  rw [Nat.mod_eq_of_lt (show k < n by omega), Nat.mod_eq_of_lt (show k < m by omega)]

/-- Every skipped slot strictly reduces the total credit. There is at
    most one unit of new credit per hit and one insertion per miss. -/
theorem skip (x rest : Nat) (h : 0 < x) : x/2 + rest < x + rest := by omega

theorem budget (hits misses skipped credit : Nat)
    (h : skipped + credit ≤ hits) :
    skipped + misses ≤ hits + misses := by omega

theorem profitable (oldMain newMain oldPacked newPacked fixed : Nat) :
    newMain + newPacked + fixed < oldMain + oldPacked + fixed ↔
    (oldMain : Int) - newMain > (newPacked : Int) - oldPacked := by omega

/-- With distinct words counted since the last occurrence, the required
    LRU slot count is one greater than this reuse distance. -/
def hits : List Nat → Nat → Nat
  | [], _ => 0
  | d :: ds, k => (if d < k then 1 else 0) + hits ds k

theorem monotone (ds : List Nat) (a b : Nat) (h : a ≤ b) :
    hits ds a ≤ hits ds b := by
  induction ds with
  | nil => simp [hits]
  | cons d ds ih =>
    simp only [hits]
    split <;> split <;> omega

theorem firstCapacity (ds : List Nat) (k target : Nat)
    (before : hits ds k < target) (after : target ≤ hits ds (k+1)) :
    ∀ n, target ≤ hits ds n ↔ k + 1 ≤ n := by
  intro n
  constructor
  · intro h
    by_cases lt : n ≤ k
    · have := monotone ds n k lt
      omega
    · omega
  · intro h
    exact Nat.le_trans after (monotone ds _ _ h)

theorem parentSlot (j : Nat) (h : 1 < j) : 0 < j/2 ∧ j/2 < j := by omega

theorem replaceLeaf (slot half : Nat) (h : 0 < half) :
    half < 1+half+slot%half ∧ 1+half+slot%half ≤ 2*half := by
  have := Nat.mod_lt slot h
  omega

theorem crossIndex (age uses : Nat) (a : age < 32) (b : uses < 32) :
    32*age+uses < 1024 := by omega

/-- After the next insertion, the post-reset cursor equals the original
    number of insertions modulo capacity. -/
theorem resetCursor (k n : Nat) (pos : 0 < n) :
    (if k%n+1 = n then 0 else k%n+1) = (k+1)%n := by
  rw [← Nat.mod_add_mod k n 1]
  have := Nat.mod_lt k pos
  split
  · rename_i h
    rw [h, Nat.mod_self]
  · exact (Nat.mod_eq_of_lt (by omega)).symm

/-- The pre-reset cursor may equal capacity until the next insertion.
    Reducing it first chooses the identical one-based slot. -/
theorem wrapCursor (s n : Nat) (h : s ≤ n) :
    (if s = n then 1 else s+1) = s%n+1 := by
  split
  · subst s
    simp
  · rw [Nat.mod_eq_of_lt (by omega)]

end Vocabulary

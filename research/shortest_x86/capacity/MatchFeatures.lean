import Std
namespace MinArc.MatchFeatures

abbrev Table := Nat → Nat
abbrev History := Nat → UInt8

-- Zero marks an empty slot. A stored index denotes the byte following a key.
def Valid (n i : Nat) := i = 0 ∨ (4 ≤ i ∧ i < n)

def insert (t : Table) (n slot : Nat) : Table :=
  fun k => if 4 ≤ n ∧ k = slot then n else t k

theorem empty (k : Nat) : Valid 0 ((fun _ => 0) k) := Or.inl rfl

theorem preserve (t : Table) (n slot : Nat) (ok : ∀ k, Valid n (t k)) :
    ∀ k, Valid (n+1) (insert t n slot k) := by
  intro k
  have h := ok k
  unfold insert
  unfold Valid at *
  split <;> omega

def key (x : History) (i : Nat) :=
  (x (i-4), x (i-3), x (i-2), x (i-1))

def choose (x : History) (n live stored : Nat) :=
  if live ≠ 0 then live
  else if stored ≠ 0 ∧ key x stored = key x n then stored else 0

theorem safe (x : History) (n a b : Nat) (ha : Valid n a) (hb : Valid n b) :
    Valid n (choose x n a b) := by
  unfold choose
  split
  · exact ha
  · split
    · exact hb
    · exact Or.inl rfl

theorem rejectCollision (x : History) (n b : Nat) (h : key x b ≠ key x n) :
    choose x n 0 b = 0 := by simp [choose, h]

def advance (enabled : Bool) (x : History) (n i : Nat) :=
  if enabled ∧ i ≠ 0 ∧ x i = x n then i+1 else 0

theorem advanceSafe (enabled : Bool) (x : History) (n i : Nat) (hi : Valid n i) :
    Valid (n+1) (advance enabled x n i) := by
  unfold advance
  unfold Valid at *
  split <;> omega

theorem continued (x : History) (n i : Nat)
    (h : key x i = key x n) (correct : x i = x n) :
    key x (i+1) = key x (n+1) := by
  simp only [key, Prod.mk.injEq] at h ⊢
  exact ⟨h.2.1, h.2.2.1, h.2.2.2, correct⟩

def feature (x : History) (n a b : Nat) :=
  let i := choose x n a b
  if i = 0 then 0 else 24832 + (x i).toNat

theorem key_agree (x y : History) (n i : Nat) (same : ∀ j < n, x j = y j)
    (lo : 4 ≤ i) (hi : i ≤ n) : key x i = key y i := by
  unfold key
  rw [same (i-4) (by omega), same (i-3) (by omega),
      same (i-2) (by omega), same (i-1) (by omega)]

-- The encoder may know a different future from the decoder.
theorem causal (x y : History) (n a b : Nat) (same : ∀ j < n, x j = y j)
    (ha : Valid n a) (hb : Valid n b) :
    feature x n a b = feature y n a b := by
  have eq : choose x n a b = choose y n a b := by
    by_cases z : b = 0
    · simp [choose, z]
    · unfold Valid at hb
      unfold choose
      rw [key_agree x y n b same (by omega) (by omega),
          key_agree x y n n same (by omega) (by omega)]
  have h := safe y n a b ha hb
  unfold Valid at h
  simp only [feature, eq]
  split
  · rfl
  · rw [same _ (by omega)]

theorem reserved (b : UInt8) (ordinary : Nat) (h : ordinary < 24832) :
    ordinary < 24832 + b.toNat ∧ 24832 + b.toNat < 32768 := by
  have := b.toNat_lt
  omega

theorem breakEven (base extra old next : Nat) :
    base + extra + next < base + old ↔ next + extra < old := by omega

-- An abstract gradient increment is applied to the selected row only.
-- Zero is the miss sentinel, never a request to train row zero.
def train (rows : Nat → Int) (id : Nat) (delta : Int) (k : Nat) :=
  if id ≠ 0 ∧ k = id then rows k + delta else rows k

theorem miss (rows : Nat → Int) (delta : Int) : train rows 0 delta = rows := by
  funext k
  simp [train]

theorem isolate (rows : Nat → Int) (delta : Int) (k : Nat) (h : k < 24832)
    (b : UInt8) : train rows (24832 + b.toNat) delta k = rows k := by
  unfold train
  split <;> first | rfl | omega

theorem trainSync (x y : History) (n a b : Nat) (same : ∀ j < n, x j = y j)
    (ha : Valid n a) (hb : Valid n b) (rows : Nat → Int) (delta : Int) :
    train rows (feature x n a b) delta = train rows (feature y n a b) delta := by
  rw [causal x y n a b same ha hb]

-- After byte n is decoded, continuing from the same prefix produces
-- the same pointer. Slot writes depend only on the old context and n.
theorem nextSync (enabled : Bool) (x y : History) (n i : Nat)
    (same : ∀ j < n+1, x j = y j) (ok : Valid n i) :
    advance enabled x n i = advance enabled y n i := by
  unfold Valid at ok
  unfold advance
  rw [same i (by omega), same n (by omega)]

theorem writeSync (x y : History) (n : Nat) (t : Table)
    (hash : (UInt8 × UInt8 × UInt8 × UInt8) → Nat)
    (same : ∀ j < n, x j = y j) :
    insert t n (hash (key x n)) = insert t n (hash (key y n)) := by
  by_cases h : 4 ≤ n
  · rw [key_agree x y n n same h (by omega)]
  · funext k
    simp [insert, h]

-- Three compiler options per plan. Include the earlier substitution plans.
def Minimum (xs : List Nat) (n : Nat) : Prop :=
  n ∈ xs ∧ ∀ x ∈ xs, n ≤ x

def book1 : List Nat := [244855, 244791, 244919, 244455, 244423, 244567, 242549, 242501, 242661, 246153, 246105, 246185, 246259, 246211, 246291, 246213, 246165, 246245]
theorem book1Min : Minimum book1 242501 := by
  unfold Minimum
  simp [book1]

def obj2 : List Nat := [81784, 81720, 81848, 78897, 78865, 79009, 77567, 77519, 77679, 82429, 82381, 82461, 82581, 82533, 82613, 82670, 82622, 82702]
theorem obj2Min : Minimum obj2 77519 := by
  unfold Minimum
  simp [obj2]

def pic : List Nat := [54966, 54902, 55030, 54484, 54452, 54596, 52010, 51962, 52122, 55590, 55542, 55622, 55471, 55423, 55503, 55522, 55474, 55554]
theorem picMin : Minimum pic 51962 := by
  unfold Minimum
  simp [pic]

end MinArc.MatchFeatures

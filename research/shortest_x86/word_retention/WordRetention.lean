import Init
namespace WordRetention

/-- Compare expected gain using the smoothed reuse fraction (r+1)/(n+2).
    All prices are in bits per offered word. -/
def accept (r n value price : Nat) : Prop := price*(n+2) ≤ (r+1)*value

theorem breakEven (r n v p : Nat) :
    accept r n v p ↔ p ≤ ((r+1)*v)/(n+2) := by
  exact (Nat.le_div_iff_mul_le (by omega)).symm

theorem moreReuse (r n v p : Nat) (h : accept r n v p) :
    accept (r+1) n v p := Nat.le_trans h (Nat.mul_le_mul_right _ (by omega))

theorem smoothed (r n : Nat) (h : r ≤ n) : 0 < r+1 ∧ r+1 < n+2 := by omega

theorem groupIndex (len value flag : Nat) (v : value ≤ 53) (f : flag ≤ 1) :
    2*((len%16)*16+value/4)+flag < 512 := by omega

structure Entry where
  value : Nat
  uses : Nat
  age : Nat

def benefit (a : Entry) := (1+a.value)*a.uses
def cheaper (a b : Entry) := benefit a * (b.age+64) ≤ benefit b * (a.age+64)
def victim (a b : Entry) :=
  if benefit b * (a.age+64) < benefit a * (b.age+64) then b else a

theorem evictsLower (a b : Entry) : cheaper (victim a b) a ∧ cheaper (victim a b) b := by
  unfold victim
  split <;> simp only [cheaper] <;> omega

def capacity (d : Nat) := if d < 2400 then 2048 else if d > 5400 then 8192 else 4096

theorem capacityRange (d : Nat) :
    capacity d = 2048 ∨ capacity d = 4096 ∨ capacity d = 8192 := by
  unfold capacity
  split <;> simp_all
  omega

/-- On an accepted miss grow by one, retire the tail, or keep size. -/
def update (n limit : Nat) := if n < limit then n+1 else if n > limit then n-1 else n

theorem updateBound (n d : Nat) (h : n ≤ 8192) :
    0 < update n (capacity d) ∧ update n (capacity d) ≤ 8192 := by
  have := capacityRange d
  unfold update
  split
  · omega
  · split <;> omega

theorem progress (n lim : Nat) (h : n ≠ lim) :
    update n lim - lim + (lim - update n lim) < n - lim + (lim - n) := by
  unfold update
  split
  · omega
  · split <;> omega

theorem liveVictim (n lim id : Nat) (full : lim ≤ n)
    (lo : 0 < id) (hi : id ≤ lim) : 0 < id ∧ id ≤ update n lim := by
  unfold update
  split
  · omega
  · split <;> omega

theorem alternate (x : Nat) (h : x < 8192) :
    x ^^^ 4096 < 8192 := by
  exact Nat.xor_lt_two_pow (n:=13) h (by decide)

theorem pairedIndex (x d : Nat) (h : x < capacity d) :
    x ^^^ (capacity d / 2) < capacity d := by
  rcases capacityRange d with hd | hd | hd <;> rw [hd] at h ⊢
  · exact Nat.xor_lt_two_pow (n:=11) h (by decide)
  · exact Nat.xor_lt_two_pow (n:=12) h (by decide)
  · exact alternate x h

example : accept 3 8 5 2 := by unfold accept; decide
example : capacity 2400 = 4096 ∧ capacity 5401 = 8192 := by decide



/-- Slot zero is the unknown class. All other slots carry one age,
    use-count and length class. This bound is checked against the
    measured number of completed words in the experiment. -/
def live (a u b : Nat) := 1 ≤ a ∧ a ≤ 19 ∧ 1 ≤ u ∧ u ≤ 19 ∧ b ≤ 1

def packing (f : Nat → Nat → Nat → Nat) (size : Nat) : Prop :=
  (∀ a u b, live a u b → 0 < f a u b ∧ f a u b < size) ∧
  (∀ a u b x y z, live a u b → live x y z →
    f a u b = f x y z → a = x ∧ u = y ∧ b = z)

theorem lengthIndex : packing (fun a u b => 2*(32*a+u)+b) 2048 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem bankIndex : packing (fun a u b => 32*a+u+1024*b) 2048 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem flipIndex : packing (fun a u b => 2*(32*a+u)+(1-b)) 2048 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem offsetIndex : packing (fun a u b => 2*(32*a+u)-(1-b)) 2048 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem tightIndex : packing (fun a u b => 40*a+2*u+b) 1024 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem reverseIndex : packing (fun a u b => 40*u+2*a+b) 1024 := by
  simp only [packing, live]
  constructor <;> intros <;> omega

theorem splitIndex : packing (fun a u b => 20*a+u+512*(1-b)) 1024 := by
  simp only [packing, live]
  constructor
  · intros; omega
  · intro a u b x y z h g eq
    have : b = z := by omega
    omega

/-- For two nonnegative masses in the same units, preserve the larger
    one. Ties replace the first candidate. No future events are assumed. -/
def keep (a b : Nat) := if b < a then a else b

theorem preservesMass (a b : Nat) : keep a b = max a b := by
  unfold keep
  split <;> omega

def moving (d t : Nat) :=
  if 5*d < 4*t then 2048 else if 5*d > 6*t then 8192 else 4096

theorem stable (d t : Nat) : moving d t = 4096 ↔ 4*t ≤ 5*d ∧ 5*d ≤ 6*t := by
  unfold moving
  split
  · omega
  · split <;> omega

theorem movingRange (d t : Nat) : moving d t = 2048 ∨ moving d t = 4096 ∨
    moving d t = 8192 := by
  unfold moving
  split
  · simp
  · split <;> simp

theorem trendBound (d t : Nat) (h : d ≤ 4096*53) (g : t ≤ 4096*53) :
    (7*t+d+4)/8 ≤ 4096*53 := by omega

/-- Both parties transition using only the completed prefix. -/
theorem synchrony {S A : Type} (step : S → A → S) (a b : S)
    (xs ys : List A) (hs : a = b) (hp : xs = ys) :
    xs.foldl step a = ys.foldl step b := by rw [hs,hp]

end WordRetention

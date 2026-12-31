import Init

namespace Sil

-- Slots share a bias when their preceding word hashes have equal low six bits.
def group (key : Nat) := key % 64
def cell (left stored : Nat) := 64 * group left + group stored

theorem bounded (left stored : Nat) : cell left stored < 4096 := by
  unfold cell group
  omega

theorem shared (left a b : Nat) (h : group a = group b) :
    cell left a = cell left b := by simp [cell, h]

-- Prefix correction selects one of two offsets at each internal byte node.
def index (node : Nat) (positive : Bool) := 2 * node + positive.toNat

theorem separate {n m : Nat} {a b : Bool} (h : index n a = index m b) :
    n = m ∧ a = b := by
  cases a <;> cases b <;> simp [index] at * <;> omega

theorem safe (n : Nat) (b : Bool) (h : n < 256) : index n b < 512 := by
  cases b <;> simp [index] <;> omega

-- Quantities here are scaled integers. The online rule adds a signed
-- residual to the selected cell, and leaves all other cells alone.
def correct (t : Nat → Int) (i : Nat) (e : Int) (j : Nat) :=
  if j = i then t j + e else t j

theorem untouched (t : Nat → Int) (i j : Nat) (e : Int) (h : j ≠ i) :
    correct t i e j = t j := by simp [correct, h]

def layout (col width indent : Nat) (leading : Bool) :=
  if col = width then 10 else if leading && decide (col < indent) then 32 else 256

theorem indentHint (c w i : Nat) (h : c ≠ w) (s : c < i) :
    layout c w i true = 32 := by simp [layout, h, s]

theorem wrapFirst (w i : Nat) (l : Bool) : layout w w i l = 10 := by
  simp [layout]

-- A review consumes the previous example before optionally queuing the new one.
structure Example where
  time : Nat
  label : Bool

def review (old : Option Example) (t : Nat) (label miss : Bool) :=
  (old, if miss then some (Example.mk t label) else none)

theorem causal (old : Option Example) (t : Nat) (y miss : Bool)
    (prior : ∀ x, old = some x → x.time < t) :
    (∀ x, (review old t y miss).1 = some x → x.time < t) ∧
    (∀ x, (review old t y miss).2 = some x → x.time = t) := by
  refine ⟨prior, ?_⟩
  cases miss <;> simp [review] <;> grind

-- Online competition among repeat, affine extrapolation and period four.
def update (e : Nat) (miss : Bool) := e * 31 / 32 + 32 * miss.toNat

theorem stable (e : Nat) (m : Bool) (h : e ≤ 1024) : update e m ≤ 1024 := by
  cases m <;> simp [update] <;> omega

def pick (a b : Nat) := if b < a then b else a

theorem cheapest (old a b c : Nat) :
    let best := pick (pick (pick old a) b) c
    best ≤ a ∧ best ≤ b ∧ best ≤ c := by
  simp only [pick]
  repeat' first | split | omega

-- A proposed byte contributes a signed hint only along the path to its leaf.
-- next is the shifted leaf at depth one below the observed prefix.
def hint (node next : Nat) : Int :=
  if next / 2 = node then (if next % 2 = 1 then 1 else -1) else 0

theorem compatible (node next : Nat) :
    hint node next ≠ 0 ↔ next = 2 * node ∨ next = 2 * node + 1 := by
  unfold hint
  repeat' first | split | omega

-- The decoder and the encoder replay the same update sequence regardless
-- of how often the proposals were wrong. The coder supplies the true bits.
theorem replay {State : Type} (step : State → Bool → State)
    (forecast : State → Nat) (a b : State) (xs ys : List Bool)
    (eq : a = b) (bits : xs = ys) :
    forecast (xs.foldl step a) = forecast (ys.foldl step b) := by
  rw [eq, bits]

end Sil

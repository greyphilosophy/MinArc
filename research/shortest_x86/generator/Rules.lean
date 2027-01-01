import Std
namespace SharedRules

-- Each cluster learns a separate binary law for a support or count decision.
abbrev Counts := Nat × Nat
def update (limit : Nat) (c : Counts) (b : Bool) : Counts :=
  let d := if b then (c.1,c.2+1) else (c.1+1,c.2)
  if c.1+c.2 ≥ limit then (d.1/2,d.2/2) else d

theorem bounded (limit : Nat) (c : Counts) (b : Bool) (h : c.1+c.2 ≤ limit)
    (pos : 0 < limit) :
    (update limit c b).1 + (update limit c b).2 ≤ limit := by
  cases b <;> simp [update] <;> split <;> omega

def weight (c : Counts) := 1 + 65534 * (2*c.2+1) / (2*(c.1+c.2)+2)

theorem positive (c : Counts) : 0 < weight c ∧ weight c < 65536 := by
  unfold weight
  have h : 65534 * (2*c.2+1) / (2*(c.1+c.2)+2) < 65534 := by
    rw [Nat.div_lt_iff_lt_mul (by omega)]
    omega
  exact ⟨Nat.add_pos_left (by decide) _, Nat.lt_trans (Nat.add_lt_add_left h 1) (by decide)⟩

def learn (limit : Nat) (bank : Nat → Counts) (key : Nat) (b : Bool) :=
  fun j => if j = key then update limit (bank key) b else bank j

theorem reuse (limit key : Nat) (bank : Nat → Counts) (b : Bool) :
    learn limit bank key b key = update limit (bank key) b := by simp [learn]

theorem isolation (limit key j : Nat) (bank : Nat → Counts) (b : Bool) (h : j ≠ key) :
    learn limit bank key b j = bank j := by simp [learn,h]

-- The emitted decision is exact for any nonempty interval and any learned law.
def cut (lo hi : Nat) (c : Counts) := lo + (hi-lo)*weight c / 65536
theorem split_valid (lo hi : Nat) (c : Counts) (h : lo < hi) :
    lo ≤ cut lo hi c ∧ cut lo hi c < hi := by
  have p := Nat.mul_lt_mul_of_pos_left (positive c).2 (show 0 < hi-lo by omega)
  have k := (Nat.div_lt_iff_lt_mul (by decide : 0 < 65536)).mpr p
  unfold cut
  omega

theorem recover (lo hi code : Nat) (c : Counts) (b : Bool)
    (h : if b then code ≤ cut lo hi c else cut lo hi c < code) :
    decide (code ≤ cut lo hi c) = b := by
  cases b <;> simp_all

-- No two different (group, byte) pairs share a dense support counter.
theorem denseKey (a b x y : Nat) (hx : x < 256) (hy : y < 256) :
    32000 + 256*a + x = 32000 + 256*b + y ↔ a = b ∧ x = y := by omega

-- A correct sequence of interval decisions reconstructs both the bits
-- and the same evolving rules, even when contexts recur out of order.
abbrev Bank := Nat → Counts
structure Event where
  key : Nat
  lo : Nat
  hi : Nat
  code : Nat
  bit : Bool

def valid (limit : Nat) (bank : Bank) : List Event → Prop
  | [] => True
  | e :: es =>
    (if e.bit then e.code ≤ cut e.lo e.hi (bank e.key)
     else cut e.lo e.hi (bank e.key) < e.code) ∧
    valid limit (learn limit bank e.key e.bit) es

def decode (limit : Nat) (bank : Bank) : List Event → List Bool
  | [] => []
  | e :: es =>
    let b := decide (e.code ≤ cut e.lo e.hi (bank e.key))
    b :: decode limit (learn limit bank e.key b) es

theorem replay (limit : Nat) (bank : Bank) (es : List Event) (h : valid limit bank es) :
    decode limit bank es = es.map Event.bit := by
  induction es generalizing bank with
  | nil => rfl
  | cons e es ih =>
    rw [valid] at h
    simp only [decode, recover _ _ _ _ _ h.1, List.map_cons, ih _ h.2]

end SharedRules

namespace SharedRules
-- The running mean selects a legal 64-counter block for any training order.
def mean (s v : Nat) := if v = 0 then 0 else s / v

theorem meanBound (s v : Nat) (h : s ≤ 24*v) : mean s v ≤ 24 := by
  unfold mean
  split
  · decide
  · have hv : 0 < v := by omega
    exact Nat.le_of_lt_succ ((Nat.div_lt_iff_lt_mul hv).mpr (by omega))

theorem observe (s v n : Nat) (h : s ≤ 24*v) (hn : n ≤ 24) :
    s+n ≤ 24*(v+1) := by omega

theorem contextBound (s v offset : Nat) (h : s ≤ 24*v) (ho : offset < 64) :
    64 * mean s v + offset < 32000 := by
  have := meanBound s v h
  omega
end SharedRules

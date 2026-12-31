import Init

namespace Followers

/-- A bucket stores the successors of contexts ending in one given byte.
    The stored clock is incremented only after a whole byte is recovered. -/
structure Point where
  stamp : Nat
  next : UInt8

def valid (clock : Nat) (bucket : List Point) :=
  ∀ p ∈ bucket, 0 < p.stamp ∧ p.stamp ≤ clock

def remember (capacity clock : Nat) (c : UInt8) (bucket : List Point) :=
  (Point.mk (clock+1) c :: bucket).take capacity

theorem causal {t : Nat} {xs : List Point} (h : valid t xs) (n : Nat) (c : UInt8) :
    valid (t+1) (remember n t c xs) ∧ (remember n t c xs).length ≤ n := by
  constructor
  · intro p hp
    rcases List.mem_cons.mp (List.mem_of_mem_take hp) with rfl | old
    · simp
    · have := h p old
      omega
  · simp [remember]
    omega

theorem ageSafe {t : Nat} {xs : List Point} (h : valid t xs) (p : Point)
    (hp : p ∈ xs) (bound : t ≤ 2252812) :
    0 < t - p.stamp + 1 ∧ t - p.stamp + 1 < 2^32 := by
  have := h p hp
  omega

/-- A better similarity score cannot increase the right-shift count. -/
theorem sharper (best a b bandwidth : Nat) (h : a ≤ b) (pos : 0 < bandwidth) :
    (best-b)/bandwidth ≤ (best-a)/bandwidth :=
  (Nat.le_div_iff_mul_le pos).mpr (Nat.le_trans (Nat.div_mul_le_self _ _) (Nat.sub_le_sub_left h _))

theorem slotBound (k n : Nat) (pos : 0 < n) :
    0 < 1+k%n ∧ 1+k%n ≤ n := by
  have := Nat.mod_lt k pos
  omega

theorem embeddingBound (bank hash : Nat) (hb : bank < 2) (hh : hash < 65536) :
    256 ≤ 256 + bank*65536 + hash ∧ 256 + bank*65536 + hash < 131328 := by
  omega

abbrev Word := List UInt8

def compatible (prefixBytes word : Word) := ∃ tail, word = prefixBytes ++ tail

theorem narrow (p w : Word) (c : UInt8) :
    compatible (p ++ [c]) w ↔ ∃ rest, w = p ++ c :: rest := by
  simp [compatible]

theorem noRevival (p w : Word) (c : UInt8) (h : ¬compatible p w) :
    ¬compatible (p ++ [c]) w := by
  intro hx
  obtain ⟨rest, hr⟩ := (narrow p w c).mp hx
  exact h ⟨c :: rest, hr⟩

theorem partition (p w : Word) (h : compatible p w) :
    w = p ∨ ∃ c, compatible (p ++ [c]) w := by
  obtain ⟨tail, rfl⟩ := h
  cases tail with
  | nil => simp
  | cons c rest => exact .inr ⟨c, (narrow _ _ _).mpr ⟨rest, rfl⟩⟩

/-- Exact integer masses before normalization and floating point smoothing.
    Redistributing the end mass proportionally among delimiter leaves
    preserves it after clearing the common denominator. -/
theorem delimiters (weights : List Nat) (ends : Nat) :
    (weights.map (fun x => ends*x)).sum = ends*weights.sum := by
  induction weights with
  | nil => simp
  | cons x xs ih => simp [ih, Nat.mul_add]

/-- The conditional variant preserves letter probability before smoothing.
    Scores share a common denominator equal to known plus unknown mass. -/
theorem firstLetter (letters known unknown denominator : Nat)
    (h : known + unknown = denominator) :
    letters * known + unknown * letters = letters * denominator := by
  rw [Nat.mul_comm unknown, ← Nat.mul_add, h]

/-- Training a hidden coordinate uses the pre-update readout weight.
    Express the two updates in integer units with the learning rate
    carried separately. -/
def train (weight grad error activation rate : Int) : Int × Int :=
  (weight + rate * error * activation, grad + weight * error)

theorem gradient (w g e x rate : Int) :
    (train w g e x rate).2 - g = w * e := by
  simp only [train]
  omega

example : compatible [97,98] [97,98,99] := ⟨[99],rfl⟩
example : ¬compatible [97,99] [97,98] := by
  rintro ⟨rest,h⟩
  simp at h
end Followers

import Std

namespace Feedback

-- Exact probability q is in units of 1/65536. Ties predict zero.
def high (q : Nat) : Bool := decide (32768 < q)
def confidence (q : Nat) : Nat := if high q then 65536-q else q
def residual (q : Nat) (bit : Bool) := bit ^^ high q

-- Conditional entropy numerator (in bits for log₂), using the convention
-- 0 log 0 = 0. Keep logarithms abstract to separate rounding from counting.
def mass (log₂ : Nat → Int) (n : Nat) := (n : Int) * log₂ n
def cellCost (log₂ : Nat → Int) (n₀ n₁ : Nat) :=
  mass log₂ (n₀+n₁) - mass log₂ n₀ - mass log₂ n₁

theorem flipCost (log₂ : Nat → Int) (a b : Nat) :
    cellCost log₂ a b = cellCost log₂ b a := by
  unfold cellCost
  rw [Nat.add_comm a b]
  omega

-- Transforming the outcomes of an exact-q histogram by MAP error only
-- permutes the counts. Any gain has to come from a changed prediction.
def errorCost (log₂ : Nat → Int) (q a b : Nat) :=
  if high q then cellCost log₂ b a else cellCost log₂ a b

theorem conditional (log₂ : Nat → Int) (q a b : Nat) :
    errorCost log₂ q a b = cellCost log₂ a b := by
  unfold errorCost
  split
  · exact flipCost _ _ _
  · rfl

theorem complement (q : Nat) (b : Bool) (bound : q ≤ 65536) (tie : q ≠ 32768) :
    confidence (65536-q) = confidence q ∧
    residual (65536-q) (!b) = residual q b := by
  cases b <;> simp [confidence, residual, high] <;> split <;> split <;> simp_all <;> omega

theorem recover (q : Nat) (b : Bool) : residual q (residual q b) = b := by
  unfold residual
  cases high q <;> cases b <;> rfl

-- The downstream mixer and correction state can have arbitrary causal
-- update functions. Both sides see the same outcome after each step.
variable {S : Type} (predict : S → Nat) (update : S → Bool → S)
def code (back : Bool) (s : S) : List Bool → List Bool
  | [] => []
  | b::bs =>
    let r := residual (predict s) b
    r :: code back (update s (if back then r else b)) bs

theorem trajectory (s : S) (bits : List Bool) :
    code predict update true s (code predict update false s bits) = bits := by
  induction bits generalizing s with
  | nil => rfl
  | cons b bs ih => simp [code, recover, ih]

-- Bit zero of the shift register is the most recent error.
def annihilator (h : Nat → Bool) := h 0 ^^ h 7
theorem annihilates (h : Nat → Bool) : annihilator h = false ↔ h 0 = h 7 := by
  unfold annihilator
  cases h 0 <;> cases h 7 <;> decide

def supports : List (List Nat) := [[0,1],[0,7],[0,8],[0,8,16]]
def synth (h : Nat → Bool) (s : List Nat) :=
  s.foldl (fun bit i => bit ^^ h i) false

theorem sparse (h : Nat → Bool) : synth h [0,7] = annihilator h := by
  simp [synth, annihilator]

theorem bounded : supports.length = 4 ∧
    ∀ s ∈ supports, s.length ≤ 3 ∧ ∀ i ∈ s, i < 32 := by decide

structure Bin where
  expected : Nat
  observed : Nat
  count : Nat

def adjust (p : Nat) (b : Bin) :=
  max (max 1 (p/2)) (min (min 65535 (2*p+1))
    (p*(1048576+b.observed)/(1048576+b.expected)))

theorem interior (q : Nat) (b : Bin) (hq : q ≤ 65536) :
    1 ≤ adjust (confidence q) b ∧ adjust (confidence q) b < 65536 := by
  unfold adjust confidence
  split <;> omega

def train (b : Bin) (p : Nat) (err : Bool) : Bin :=
  let n := b.count+1
  let d := if n = 4096 then 2 else 1
  ⟨(b.expected+p)/d, (b.observed+err.toNat*65536)/d, n/d⟩

def safe (b : Bin) := b.count < 4096 ∧ b.expected ≤ b.count*32768 ∧
  b.observed ≤ b.count*65536

theorem trainSafe (b : Bin) (p : Nat) (err : Bool) (hs : safe b) (hp : p ≤ 32768) :
    safe (train b p err) := by
  unfold safe at *
  cases err <;> simp [train] <;> split <;> omega

-- Signed marginal prices for the affected interval, suffix and overhead.
def accept (localDelta futureDelta overhead : Int) : Bool :=
  decide (localDelta + futureDelta + overhead < 0)

theorem disruption (a b tailA tailB feeA feeB : Int) :
    accept (b-a) (tailB-tailA) (feeB-feeA) = true ↔
      b + tailB + feeB < a + tailA + feeA := by
  simp [accept]
  omega

end Feedback

namespace Feedback
-- (arithmetic bytes, selector bytes, reader including headers and padding)
abbrev Price := Nat × Nat × Nat
def bytes (x : Price) := x.1 + x.2.1 + x.2.2
def calgary : List Price :=
  [(654257,0,2372), (653479,0,2805), (653292,0,2861), (653769,0,2794),
   (653543,0,2851), (653556,0,2852), (653598,0,2852), (653678,0,2860),
   (656478,576,2592), (658691,576,2592)]

theorem measuredMinimum :
    (653292,0,2861) ∈ calgary ∧ bytes (653292,0,2861) = 656153 ∧
    (∀ r ∈ calgary, 656153 ≤ bytes r) ∧
    bytes (654257,0,2372) - bytes (653292,0,2861) = 476 := by decide
end Feedback

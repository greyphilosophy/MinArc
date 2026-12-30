import Contexts

namespace Gln.Switch
open Contexts
abbrev Mask := Fin 32
abbrev Channel := Fin 5
def on (m : Mask) (j : Channel) := m.val.testBit j.val
def masks := List.finRange 32

theorem covers (m : Mask) : m ∈ masks := by
  have h : ∀ x : Mask, x ∈ masks := by decide
  exact h m
theorem count : masks.length = 32 := by decide
theorem noDuplicates : masks.Nodup := by decide

def number (s : Channel → Bool) : Nat :=
  (s 0).toNat + 2*(s 1).toNat + 4*(s 2).toNat + 8*(s 3).toNat + 16*(s 4).toNat

theorem mask_number : ∀ m : Mask, number (on m) = m.val := by decide +kernel

theorem injective (a b : Mask) (h : on a = on b) : a = b := by
  apply Fin.ext
  rw [← mask_number a, ← mask_number b, h]

theorem complete (s : Channel → Bool) : ∃ m ∈ masks, on m = s := by
  have h : number s < 32 := by
    unfold number
    cases s 0 <;> cases s 1 <;> cases s 2 <;> cases s 3 <;> cases s 4 <;> decide
  refine ⟨⟨number s,h⟩, covers _, ?_⟩
  funext j
  have small : j = 0 ∨ j = 1 ∨ j = 2 ∨ j = 3 ∨ j = 4 := by
    have : ∀ i : Channel, i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 ∨ i = 4 := by decide
    exact this j
  rcases small with rfl|rfl|rfl|rfl|rfl <;>
    unfold on number <;> simp only <;>
    cases s 0 <;> cases s 1 <;> cases s 2 <;> cases s 3 <;> cases s 4 <;> decide

-- All masks share the same per-prefix histories. Each channel learns
-- from its own calibrated probability. Signed shifts are floor division.
abbrev Bank := Channel → Nat → Int
def offset (v : Int) := (v+2048) / 4096
def clip (x : Int) := max 0 (min 8192 x)
def update (v bit index : Int) (p : Int → Int) :=
  max (-393216) (min 393216 (v + (bit*65536 - p (clip (index+offset v))) / 8))

def learn (b : Bank) (key : Channel → Nat) (bit index : Int) (p : Int → Int) : Bank :=
  fun j k => if k = key j then update (b j k) bit index p else b j k

theorem independent (a b : Bank) (j : Channel) (h : a j = b j)
    (key : Channel → Nat) (bit index : Int) (p : Int → Int) :
    learn a key bit index p j = learn b key bit index p j := by
  funext k
  simp [learn, h]

theorem offsetBound (v bit index : Int) (p : Int → Int) :
    -96 ≤ offset (update v bit index p) ∧ offset (update v bit index p) ≤ 96 := by
  unfold offset update
  omega

def total (m : Mask) (ds : Channel → Int) : Int :=
  ((List.finRange 5).map fun j => if on m j then ds j else 0).sum

theorem empty (ds : Channel → Int) : total 0 ds = 0 := by rfl

def score (m : Mask) (ds : Channel → Int) (index : Int) := clip (index + total m ds)

theorem scoreBound (m : Mask) (ds : Channel → Int) (index : Int) :
    0 ≤ score m ds index ∧ score m ds index ≤ 8192 := by
  unfold score clip
  omega

-- Transfer a finite measured price comparison to every Boolean subset.
theorem minimum (price : Mask → Nat) (w : Mask)
    (h : ∀ m : Mask, price w ≤ price m) (s : Channel → Bool) :
    ∃ m ∈ masks, on m = s ∧ price w ≤ price m := by
  obtain ⟨m, hm, eq⟩ := complete s
  exact ⟨m,hm,eq,h m⟩

end Gln.Switch

namespace Gln.Switch

-- Replay of a shared prefix is valid when every local decoder returns
-- the same bit. Each local interval may have a different restart history.
def agree (b : Mask → Bool) : Bool := masks.all (fun m => b m == b 0)
theorem lockstep (b : Mask → Bool) (h : agree b) (m : Mask) :
    b m = b 0 := by
  exact of_decide_eq_true (by simpa using List.all_eq_true.mp h m (covers m))

def imageCost (n reader bits : Nat) : Nat :=
  reader + 11 + (n+32767)/32768 + (bits+39)/8

structure Measured where
  reader : Nat
  bits : List Nat
  selected : Nat
  image : Nat

def check (n winner : Nat) (r : Measured) : Bool :=
  r.bits.length == 5 && r.selected < 5 &&
  imageCost n r.reader (r.bits.getD r.selected 0) == r.image &&
  winner <= r.image &&
  r.bits.all (fun b => r.image <= imageCost n r.reader b)

theorem lower (n winner : Nat) (r : Measured) (h : check n winner r)
    (b : Nat) (hb : b ∈ r.bits) : winner ≤ imageCost n r.reader b := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at h
  exact Nat.le_trans h.1.2 (h.2 b hb)

end Gln.Switch

namespace Gln.Switch
open Gln.Contexts

-- Each selected column keeps the same slot addressing and residual
-- updates when other columns are omitted by the C++ specializer.
def address (history pre : UInt32) : Nat :=
  (MinArc.Adaptive.hash32 (history + pre*0x9e3779b9)).toNat / 16384

theorem addressBound (history pre : UInt32) : address history pre < 262144 := by
  unfold address
  have h := (MinArc.Adaptive.hash32 (history + pre*0x9e3779b9)).toNat_lt
  omega

def forecasts (m : Mask) (ds : Channel → Int) (index qp : Int)
    (fine : Int → Int) : List Int :=
  let z := score m ds index - 4096
  [fine (4096+z), qp * 16384, fine (clip (4096 + (z*15).tdiv 16)),
    fine (clip (4096 + (z*17).tdiv 16))]

theorem guidedPreserved (m : Mask) (ds : Channel → Int) (index qp : Int)
    (fine : Int → Int) :
    (forecasts m ds index qp fine)[1]? = some (qp*16384) := by rfl

def packed (m : Mask) (ds : Channel → Int) : List Int :=
  ((List.finRange 5).filter (on m)).map ds

theorem sameOffset (m : Mask) (ds : Channel → Int) :
    (packed m ds).sum = total m ds := by
  unfold packed total
  generalize List.finRange 5 = xs
  induction xs with
  | nil => rfl
  | cons j xs ih =>
    cases h : on m j <;> simp [h, ih]

end Gln.Switch

import Std

namespace Carry
abbrev Bytes := Array UInt8

-- The interface and the execution context are part of the cache identity.
structure Spec where
  manifest : String
  target : String
  interfaceName : String
  context : String
  deriving DecidableEq

-- (1) The checker compares every byte, rather than assuming digest injectivity.
def byteEq (seen inner : Bytes) : Bool := decide (seen = inner)
theorem unpackExact {a b : Bytes} (h : byteEq a b = true) : a = b :=
  of_decide_eq_true h

-- (2) A successful run is a premise. Bytes alone never establish it.
variable (Runs : Bytes → Spec → Prop)
structure Receipt (inner : Bytes) (spec : Spec) : Prop where
  ok : Runs inner spec

-- (3) The relation requires explicit evidence that the launcher and the
-- environment actually preserve execution. Failed launch or resource
-- exhaustion cannot be silently treated as successful reconstruction.
def Launch (outer seen : Bytes) (spec : Spec) : Prop :=
  Runs seen spec → Runs outer spec

theorem compose {outer seen inner : Bytes} {spec : Spec}
    (exactBytes : byteEq seen inner = true) (handoff : Launch Runs outer seen spec)
    (source : Receipt Runs inner spec) : Receipt Runs outer spec := by
  have eq := unpackExact exactBytes
  exact ⟨handoff (eq.symm ▸ source.ok)⟩

-- (4) A receipt is transported across an edge only under the same contract.
def reusable (seen inner : Bytes) (requested stored : Spec) : Bool :=
  byteEq seen inner && decide (requested = stored)

theorem cacheKey (a b : Bytes) (x y : Spec) :
    reusable a b x y = true ↔ a = b ∧ x = y := by simp [reusable, byteEq]

theorem reuse {outer a b : Bytes} {x y : Spec} (hit : reusable a b x y = true)
    (h : Launch Runs outer a x) (old : Receipt Runs b y) : Receipt Runs outer x := by
  obtain ⟨rfl, rfl⟩ := (cacheKey a b x y).mp hit
  exact compose Runs (inner := a) (by simp [byteEq]) h old

-- (5) Exact equality of the current bytes and contract alone cannot promote
-- an unverified source. Cost-only candidates never displace verified entries.
inductive Action where
  | replay | conditional | carry
  deriving DecidableEq

def route (hit source : Bool) : Action :=
  if !hit then .replay else if source then .carry else .conditional

theorem carryIff (hit source : Bool) :
    route hit source = .carry ↔ hit = true ∧ source = true := by
  cases hit <;> cases source <;> decide

theorem invalidated {a b : Bytes} {x y : Spec} (changed : a ≠ b ∨ x ≠ y)
    (source : Bool) : route (reusable a b x y) source = .replay := by
  have h : reusable a b x y ≠ true := by
    rw [Ne, cacheKey]
    exact fun h => changed.elim (· h.1) (· h.2)
  simp [route, Bool.eq_false_iff.mpr h]

def keep (old price : Nat) (act : Action) :=
  if act = .carry then min old price else old

theorem nonRegression (old price : Nat) (act : Action) : keep old price act ≤ old := by
  unfold keep
  split <;> omega

theorem noPromotion (old price : Nat) :
    keep old price (route true false) = old := rfl

theorem measured : 1195 + 12429 + 555044 = 568668 ∧
    23000 + 555044 = 578044 ∧ 568668 + 214 = 568882 ∧
    568668 + 38 = 548447 + 20259 := by decide

end Carry

-- The two files are freshly observed handoff bytes and a pinned reference.
-- This executable checks the first premise only.
def main (args : List String) : IO UInt32 := do
  let [seen, expected] := args | return 2
  let a ← IO.FS.readBinFile seen
  let b ← IO.FS.readBinFile expected
  if Carry.byteEq a.data b.data then
    IO.println s!"matched {a.size}"
    return 0
  return (1 : UInt32)

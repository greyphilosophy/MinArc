import Std

/-! MinArc General 1.0-rc1 vs the OCM1 research build.
Same chunks, same original member costs, successful processing. Costs
are in bytes, including member-specific tags, headers and termination.
The decoder is shared infrastructure and excluded from the archive cost.
This file verifies the selection arithmetic, not the codec implementations.
Run with Lean 4.19.0 and Std. -/
namespace MinArc.OCM1

-- The CLI compares native candidates first, then applies its literal fallback.
def cli (original online raw : Nat) :=
  let winner := if online < original then online else original
  if winner >= raw + 1 then raw + 1 else winner

theorem cli_equivalence (original online raw : Nat) :
    cli original online raw = min (min original (raw+1)) online := by
  unfold cli
  dsimp only
  split <;> split <;> omega

-- General includes any literal fallback. None means the challenger was skipped.
structure Chunk where
  general : Nat
  online : Option Nat

def selected (c : Chunk) := min c.general (c.online.getD c.general)

-- MNA1 has a 48-byte header and 40 bytes of framing per chunk.
def size (cost : Chunk → Nat) : List Chunk → Nat
| [] => 48
| c :: cs => 40 + cost c + size cost cs

theorem no_larger (cs : List Chunk) :
    size selected cs ≤ size Chunk.general cs := by
  induction cs with
  | nil => exact Nat.le_refl _
  | cons c cs ih =>
    exact Nat.add_le_add (Nat.add_le_add_left (Nat.min_le_left _ _) 40) ih

theorem strict_iff (cs : List Chunk) :
    size selected cs < size Chunk.general cs ↔ ∃ c ∈ cs, selected c < c.general := by
  induction cs with
  | nil => simp [size]
  | cons c cs ih =>
    have h := no_larger cs
    have k : selected c ≤ c.general := Nat.min_le_left _ _
    simp only [size, List.mem_cons, or_and_right, exists_or, exists_eq_left, ← ih]
    omega
#print axioms no_larger
#print axioms strict_iff

-- Real member lengths excluding the identical 88 bytes of framing.
example : size selected [⟨4097, some 4117⟩] = 4185 := by decide
example : size selected [⟨445, some 230⟩] = 318 := by decide
example : size selected [⟨2, none⟩] = 90 := by decide
example : size selected [] = 48 := by decide

-- Even with an additional decoder cost, the exact break-even test is simple.
theorem bundle_smaller (cs : List Chunk) (extra : Nat) :
    size selected cs + extra < size Chunk.general cs ↔
    extra < size Chunk.general cs - size selected cs := by omega

end MinArc.OCM1

import proofs.GuildHistory

namespace MinArc.Guild.Tables

-- Magnitude of the signed byte, followed by the integer octave approximation.
def mag (x : UInt8) : UInt8 := if x < 128 then x else 0 - x
def octave (x : UInt8) : UInt8 :=
  UInt8.ofNat ((32 + x.toNat % 32) * 2^(x.toNat / 32) / 32)
def stage (x : UInt8) := octave (mag (mag x))

set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem constant (x : UInt8) : stage (stage x) = 1 := by
  have h : ∀ i : Fin 256, stage (stage (UInt8.ofNat i.val)) = 1 := by decide +kernel
  simpa using h ⟨x.toNat, x.toNat_lt⟩

-- The one-stage alternative is not constant.
example : octave (mag 127) = 15 := by decide

open MinArc.Guild.History

theorem predecessor (xs : List UInt8) (s : List UInt8) :
    trans (residual (stage ∘ stage ∘ oldest)) advance s xs =
      xs.map (fun x => x - 1) := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp only [History.trans, List.map_cons, ih, residual, Function.comp_apply, constant]

def quotient (x : UInt8) := (x.toNat % 2) / max x.toNat 1
def cube (x : UInt8) := x * x * x
def span (x : UInt8) := if x < 1 then 0 else if x < 2 then 1 else if x < 4 then 2 else
  if x < 8 then 3 else if x < 16 then 4 else if x < 32 then 5 else
  if x < 64 then 6 else if x < 128 then 7 else 8
def singleOne (x : UInt8) : Nat := if x = 1 then 1 else 0

set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem tables (x : UInt8) :
    quotient x = singleOne x ∧ singleOne (cube x) = singleOne x ∧
    (if span x = 1 then 1 else 0 : Nat) = singleOne x := by
  have h : ∀ i : Fin 256, let v := UInt8.ofNat i.val
                          quotient v = singleOne v ∧ singleOne (cube v) = singleOne v ∧
                          (if span v = 1 then 1 else 0 : Nat) = singleOne v := by decide +kernel
  simpa using h ⟨x.toNat, x.toNat_lt⟩


-- Every input except 1 is linked to 0 by alternating equal spans and
-- equal cubes. In particular, 2 and 66 have the same cube, as do 4 and 20.
def a (x : UInt8) := if x < 4 then 2 else if x < 8 then 4 else x &&& 248
def b (x : UInt8) := if x < 4 then 66 else if x < 8 then 20 else a x
def c (x : UInt8) := if x < 4 then 64 else if x < 8 then 16 else a x

set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem links (x : UInt8) (hx : x ≥ 2) :
    span x = span (a x) ∧ cube (a x) = cube (b x) ∧
    span (b x) = span (c x) ∧ cube (c x) = cube 0 := by
  have h : ∀ i : Fin 256, let v := UInt8.ofNat i.val
                          v ≥ 2 → span v = span (a v) ∧ cube (a v) = cube (b v) ∧
                            span (b v) = span (c v) ∧ cube (c v) = cube 0 := by decide +kernel
  simpa using h ⟨x.toNat, x.toNat_lt⟩ (by simpa using hx)

-- Canonical class labels use 0 and 1 for the first two distinct inputs.
theorem common (f : UInt8 → Nat) (g : Nat → Nat)
    (agree : ∀ x, f (cube x) = g (span x))
    (zero : f (cube 0) = 0) (one : f (cube 1) = 1) (x : UInt8) :
    f (cube x) = quotient x := by
  rw [(tables x).1]
  by_cases h0 : x = 0
  · subst x; exact zero
  by_cases h1 : x = 1
  · subst x; exact one
  obtain ⟨s,t,u,v⟩ := links x (by bv_decide)
  rw [agree, s, ← agree, t, agree, u, ← agree, v, zero, singleOne, if_neg h1]

theorem common_residual (f : UInt8 → Nat) (g : Nat → Nat)
    (agree : ∀ x, f (cube x) = g (span x))
    (zero : f (cube 0) = 0) (one : f (cube 1) = 1) :
    blockResidual (fun x => UInt8.ofNat (f (cube x))) =
    blockResidual (fun x => UInt8.ofNat (quotient x)) :=
  same_table _ _ (fun x => congrArg UInt8.ofNat (common f g agree zero one x))

-- Haar nibble difference, choose two modulo 256, reflect, saturate.
def chain (x : UInt8) : UInt8 :=
  let d := ((x >>> 4) - (x &&& 15)).toNat
  UInt8.ofNat (min 15 (255 - (d * (d-1) / 2) % 256))

def sparse (x : UInt8) : UInt8 := if x = 15 then 7 else 15

set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem collapse : blockResidual chain = blockResidual sparse := by
  apply same_table
  intro x
  have h : ∀ i : Fin 256, chain (UInt8.ofNat i.val) = sparse (UInt8.ofNat i.val) :=
    by decide +kernel
  simpa using h ⟨x.toNat, x.toNat_lt⟩

end MinArc.Guild.Tables

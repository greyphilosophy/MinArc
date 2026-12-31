namespace FinalLoss

-- A policy can include its decoder, training procedure, initialization and
-- rounding. valid must require causal decoding and exact reconstruction.
-- No finiteness assumption on the set of policies is required.
theorem attained {P : Type} (valid : P → Prop) (bytes : P → Nat)
    (seed : P) (ok : valid seed) :
    ∃ p, valid p ∧ ∀ q, valid q → bytes p ≤ bytes q := by
  classical
  suffices aux : ∀ n : Nat, ∀ a, valid a → bytes a = n →
      ∃ p, valid p ∧ ∀ q, valid q → bytes p ≤ bytes q from
    aux (bytes seed) seed ok rfl
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro a ha eq
    by_cases h : ∃ b, valid b ∧ bytes b < n
    · obtain ⟨b,hb,lt⟩ := h
      exact ih (bytes b) lt b hb rfl
    · refine ⟨a,ha,?_⟩
      intro b hb
      rw [eq]
      exact Nat.le_of_not_gt (fun lt => h ⟨b,hb,lt⟩)

-- A single strict witness upgrades existence to strict progress.
theorem improvement {P : Type} (valid : P → Prop) (bytes : P → Nat)
    (base trial : P) (ok : valid trial) (gain : bytes trial < bytes base) :
    ∃ p, valid p ∧ bytes p < bytes base ∧ ∀ q, valid q → bytes p ≤ bytes q := by
  obtain ⟨p,hp,h⟩ := attained valid bytes trial ok
  exact ⟨p,hp,Nat.lt_of_le_of_lt (h trial ok) gain,h⟩

-- PR 153. Suffix pooling beats shared on stream length but loses overall.
example : 493708 < 493731 ∧
    493708 + 14473 + 61369 > 493731 + 14399 + 61369 := by decide

-- Two experts are averaged at equal weight. On balanced pairs the first
-- expert maximizes its own likelihood at 2/4. With the second fixed at
-- 3/4 the final likelihood is maximal when the first supplies 1/4.
def localMass (a : Nat) := a * (4-a)
def mixedMass (a : Nat) := (a+3) * (5-a)
theorem opposite : (List.range 5).all (fun a =>
    decide (localMass a ≤ localMass 2 ∧ mixedMass a ≤ mixedMass 1)) = true ∧
    localMass 1 < localMass 2 ∧ mixedMass 2 < mixedMass 1 := by decide

-- Inclusive interval from research/dynamics_interval.h. A deferred E3
-- shift costs one eventual bit. Finish adds two bits then pads to bytes.
structure Interval where
  lo : Nat
  hi : Nat
  bits : Nat

def quarter : Nat := 1073741824

def norm : Nat → Interval → Option Interval
  | 0, _ => none
  | k+1, s =>
    let move := fun b => norm k ⟨2*(s.lo-b), 2*(s.hi-b)+1, s.bits+1⟩
    if s.hi < 2*quarter then move 0
    else if s.lo ≥ 2*quarter then move (2*quarter)
    else if s.lo ≥ quarter ∧ s.hi < 3*quarter then move quarter
    else some s

def code (p : Nat) (y : Bool) (s : Interval) : Option Interval :=
  let mid := s.lo + (s.hi-s.lo)*(2*p+1)/65536
  if mid ≥ s.hi then none
  else norm 33 (if y then {s with hi := mid} else {s with lo := mid+1})

def toy (a : Nat) : Option Nat := do
  let p := min 32767 ((a+3)*4096)
  let s ← (List.range 256).foldlM (fun s i => code p (i%2 == 1) s)
    (⟨0,4294967295,0⟩ : Interval)
  return (s.bits+2+7)/8

theorem actualBytes : (List.range 5).map toy =
    [some 34, some 33, some 34, some 39, some 52] := by native_decide

-- Cached Calgary shared forecast from PR 153. External measurements.
-- Each row is (group mask, policy, main bytes). Policy 0 means control,
-- 1..32 use the existing window model. Larger policies encode
-- 16 * bin index bits + rate shift. Mask 1 covers file indices < 10,
-- mask 2 the rest. The two groups use independent calibration states.
def rows : List (Nat × Nat × Nat) := [
  (0, 0, 493731),
  (1, 1, 493794),
  (1, 4, 493811),
  (1, 8, 493809),
  (1, 16, 493865),
  (1, 32, 493752),
  (1, 73, 493796),
  (1, 76, 493735),
  (1, 79, 493729),
  (1, 137, 493783),
  (1, 140, 493731),
  (1, 143, 493731),
  (2, 1, 493754),
  (2, 4, 493743),
  (2, 8, 493743),
  (2, 16, 493731),
  (2, 32, 493731),
  (2, 73, 493734),
  (2, 76, 493730),
  (2, 79, 493731),
  (2, 137, 493733),
  (2, 140, 493731),
  (2, 143, 493731),
  (3, 1, 493816),
  (3, 4, 493823),
  (3, 8, 493821),
  (3, 16, 493866),
  (3, 32, 493752),
  (3, 73, 493799),
  (3, 76, 493734),
  (3, 79, 493729),
  (3, 137, 493784),
  (3, 140, 493731),
  (3, 143, 493731)]

def menu := [(0,0)] ++ [1,2,3].flatMap (fun m =>
  [1,4,8,16,32,73,76,79,137,140,143].map (fun n => (m,n)))

theorem coverage :
    ((rows.map (fun r => (r.1,r.2.1))).mergeSort (fun a b =>
      decide (256*a.1+a.2 ≤ 256*b.1+b.2))) = menu ∧ menu.length = 34 := by
  native_decide

theorem measured : rows.all (fun r => decide (493729 ≤ r.2.2)) = true ∧
    (rows.filter (fun r => r.2.2 == 493729)) =
    [(1,79,493729),(3,79,493729)] := by decide

theorem leastPayload (r : Nat × Nat × Nat) (h : r ∈ rows) : 493729 ≤ r.2.2 :=
  of_decide_eq_true (List.all_eq_true.mp measured.1 r h)

-- This comparison assumes unchanged framing and the measured stream.
theorem packedLimit (packed : Nat) :
    493729 + packed + 61369 < 569499 ↔ packed ≤ 14400 := by omega

end FinalLoss

namespace FinalLoss

-- Absolute magnitude of the signed correction with truncation toward zero.
-- The clamped accumulator divided by 2^rate has magnitude <= 32768.
theorem boundedStep (v p : Nat) (hv : v ≤ 32768) (hp : p ≤ 32767) :
    let d := v*p*(32767-p)/1073741824
    d ≤ p ∧ p+d ≤ 32767 := by
  have hq : 32767-p ≤ 32768 := by omega
  have a := Nat.mul_le_mul (Nat.mul_le_mul_right p hv) hq
  have b := Nat.mul_le_mul_right (32767-p)
    (Nat.mul_le_mul hv (show p ≤ 32768 by omega))
  omega

theorem cannotRecover (payload packed : Nat) (p : 493729 ≤ payload)
    (q : 14399 ≤ packed) : 569445 < payload + packed + 61369 := by omega

end FinalLoss

namespace FinalLoss
-- Unlike an isolated probability gain this is an executable test.
-- The new reader would need to fit in 14416 bytes even after calibration.
theorem crossLimit (packed : Nat) :
    493659 + packed + 61369 < 569445 ↔ packed ≤ 14416 := by omega
end FinalLoss

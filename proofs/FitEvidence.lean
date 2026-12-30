import proofs.FinalFit

namespace MinArc.FitEvidence

-- Two frames from the uninterrupted 16 MiB study. Each range size
-- already includes termination and padding. Readers are matched builds.
structure Price where
  first : Nat
  second : Nat
  reader : Nat
  gains : Nat := 0
  lastJoint : Nat := 1122

def archive (p : Price) :=
  48 + (3988 + 1289 + 1035 + 49 + p.gains + p.first) +
       (3535 + 1450 + p.lastJoint + 49 + p.gains + p.second)

def packageBytes (p : Price) (copies : Nat) := p.reader + copies * archive p

def control : Price := {first := 1804742, second := 1780878, reader := 96928 + 3147}
def fixed : Price := {first := 1804640, second := 1780551, reader := 104179, gains := 5*2}
def gradient : Price := {first := 1804750, second := 1780684, reader := 104179}
def diagonal : Price := {first := 1804594, second := 1780587, reader := 104179}
def joint : Price := {first := 1804587, second := 1780582, reader := 104187}
def pruned : Price := {joint with second := 1789417, lastJoint := 5}

theorem totals : [control, fixed, gradient, diagonal, joint, pruned].map archive =
    [3598185,3597776,3597999,3597746,3597734,3605452] := by decide

-- Natural training policies old, 8 (identical to control), and 12.
theorem natural : 3610089 = archive control + 11904 ∧
    3599010 = archive control + 825 := by decide

theorem rankings : ∀ p ∈ [control, fixed, gradient, diagonal, joint, pruned],
    archive joint ≤ archive p ∧ packageBytes control 1 ≤ packageBytes p 1 := by decide

theorem pruningLoss : MinArc.FinalFit.prune false 8388608 261073984 = true ∧
    joint.lastJoint = pruned.lastJoint + 1117 ∧ pruned.second = joint.second + 8835 ∧
    archive pruned = archive joint + 7718 := by decide

-- Hold per-archive costs constant and distribute a single reader.
theorem amortization (copies : Nat) :
    packageBytes joint copies < packageBytes control copies ↔ 10 ≤ copies := by
  change 104187 + copies * 3597734 < 100075 + copies * 3598185 ↔ _
  omega

#print axioms rankings
#print axioms amortization
end MinArc.FitEvidence

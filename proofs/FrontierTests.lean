import proofs.Frontier

namespace MinArc.Frontier.Examples

-- One complete program, an open subtree, and a partly priced leaf.
def openRows : List Entry :=
  [⟨1,0,3,some 18⟩, ⟨2,1,0,none⟩, ⟨3,0,16,none⟩]

example : Bracket openRows 3 18 := by apply checkSound; decide +kernel
example : reach 3 18 2 = .no := by decide +kernel
example : reach 3 18 3 = .unknown := by decide +kernel
example : reach 3 18 18 = .yes := by decide +kernel
example : check openRows 4 18 = false := by decide +kernel
example : check openRows 3 17 = false := by decide +kernel

-- Tied unseen branches cannot improve the incumbent. It is safe to
-- prune them for minimization, even if they too could reach 12 bytes.
def tied : List Entry :=
  [⟨1,0,3,some 18⟩, ⟨2,0,10,some 12⟩, ⟨3,0,9,none⟩]

example : Bracket tied 12 12 := by apply checkSound; decide +kernel
example : ∀ costs, Completion tied costs → Minimum costs 12 := by
  intro costs valid
  exact closed (checkSound (by decide +kernel : check tied 12 12 = true)) valid

-- Missing witnesses, inconsistent accounting and a suboptimal incumbent.
example : check [] 0 0 = false := by decide +kernel
example : check [⟨2,1,0,none⟩] 3 3 = false := by decide +kernel
example : check [⟨2,1,5,some 7⟩] 7 7 = false := by decide +kernel
example : check tied 12 18 = false := by decide +kernel
example : check tied 11 12 = false := by decide +kernel

-- The supplied middle-state representatives need only preserve the
-- shortest distance to each reachable state.
private def toggle (x b : Bool) := if b then !x else x
private theorem toggleInverse : ∀ x b, toggle (toggle x b) b = x := by decide +kernel
example : ∃ p : List Bool, p.length ≤ 1 + 1 ∧ p.length ≤ 1 ∧
    run toggle false p = true := by
  rw [meetIff toggle toggle toggleInverse toggleInverse]
  exact ⟨[],[true],by decide,by decide,by decide,rfl⟩

example : retain 12 12 = 12 := by decide +kernel
example : retain 12 (1+4+8) = 12 := by decide +kernel

#print axioms walkBack
#print axioms meetIff
#print axioms meetRepresentatives
#print axioms frontierBound
#print axioms programBound
#print axioms ineligible
#print axioms replacePrefix
#print axioms cancelPair
#print axioms commutePair
#print axioms checkSound
#print axioms sandwich
#print axioms closed
#print axioms reachSound
#print axioms sharp
#print axioms unknownSharp
#print axioms liftBound
#print axioms aggregate
end MinArc.Frontier.Examples

import proofs.Optimize
open MinArc.Joint MinArc.Optimize

private def shared : Menu := [[⟨6,[]⟩, ⟨3,[0]⟩], [⟨6,[]⟩, ⟨3,[0]⟩]]
private def win : Plan := [⟨3,[0]⟩, ⟨3,[0]⟩]

-- Charging the same fee twice would incorrectly prove 12.
example : dualOK [(5,0)] shared [(6,[3]),(6,[3])] 12 = false := by decide +kernel
example : checkPlan shared [⟨3,[0]⟩] = false := by decide +kernel
example : dominates ⟨3,[0]⟩ ⟨6,[]⟩ = false := by decide +kernel
example : ∀ q, allowed [5] shared q → (12 : Int) - cost [5] q ≤ 1 := by
  have h := closure (fees := [5]) (m := shared) (p := win) (rs := [(6,[3]),(5,[2])])
    (checked (by decide +kernel)) (by decide +kernel) 12
  exact h

namespace MinArc.V1
example (p : Bytes) : Equiv (1 :: 7 :: 7 :: 7 :: 9 :: 8 :: p) (1 :: 7 :: p) :=
  (rewrite_sound (Rewrite.next [.byte 7] (7 :: 7 :: 9 :: 8 :: p) _
    (Rewrite.next [.byte 7] (9 :: 8 :: p) _ (Rewrite.stop (1 :: 7 :: p))))).1
end MinArc.V1

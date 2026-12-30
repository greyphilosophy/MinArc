import proofs.Knowledge
open MinArc.V1 MinArc.Knowledge

example (x : Bytes) : (∃ r : Recipe, r.Valid x ∧ r.bill.total = minLength x) ∧
    ∀ r : Recipe, r.Valid x → minLength x ≤ r.bill.total := joint_minimum x

-- Same output, three ways to pay for it. No new file format.
def raw : Recipe := ⟨some [8,1,2,3,4], [], []⟩
def hybrid : Recipe := ⟨none, [.apply 9 (by decide) (by decide) (by decide), .run 4 1], [8]⟩
def explicitHead : Recipe := ⟨some [1,2,3,4], [], [8]⟩
example : raw.Valid [8,1,2,3,4] := by decide
example : hybrid.Valid [8,1,2,3,4] := by decide
example : explicitHead.Valid [8,1,2,3,4] := by decide
example : hybrid.wire = [1,8,9,2,4,1] := by decide
example : hybrid.bill.total = raw.bill.total ∧
    hybrid.bill.total < explicitHead.bill.total := by decide

-- A shorter residual can lose when it requires more stored information.
def generated : Recipe := ⟨none, [.run 8 65], []⟩
def literalEight : Recipe := ⟨some [65,65,65,65,65,65,65,65], [], []⟩
def mixed : Recipe := ⟨none, [.run 7 65], [65]⟩
example : generated.Valid (List.replicate 8 65) ∧ literalEight.Valid (List.replicate 8 65) ∧
    mixed.Valid (List.replicate 8 65) := by decide
example : literalEight.bill.residual < mixed.bill.residual ∧
    mixed.bill.total < literalEight.bill.total := by decide
example : generated.bill.total = 3 ∧ mixed.bill.total = 5 ∧ literalEight.bill.total = 9 := by decide

-- All components have a zero-cost witness separately. Their sum is unattainable.
example : generated.bill.stored = 0 ∧ literalEight.bill.generator = 0 ∧
    generated.bill.residual = 0 ∧ generated.bill.framing = 0 ∧
    minLength (List.replicate 8 65) = 3 := by decide

example (r : Recipe) : r.absorb.wire = r.wire ∧ r.absorb.bill.residual = 0 ∧
    r.absorb.bill.total = r.bill.total := absorb_spec r
example : mixed.absorb.bill.generator = 5 ∧ mixed.absorb.bill.residual = 0 ∧
    mixed.absorb.wire = mixed.wire := by decide

-- Conditional on previously purchased dependencies. Fixed positions and no rounding.
example : 30 < 55 ∧ 55 < 30 + 40 := by decide
example : 40 + 4 * 6 = 4 * 16 ∧ 40 + 5 * 6 < 5 * 16 := by decide
